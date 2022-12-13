from flask    import Response
from flask    import g
from flask    import current_app
from flask    import redirect
from flask    import send_file
from flask    import request
from flask    import jsonify
from schema   import Schema
from schema   import And
from schema   import Use
from schema   import Or
from schema   import Optional
from schema   import SchemaError
from datetime import datetime

import psycopg2
import json
import time

def getFile(fileID):
  current_app.logger.info('Locating file %s', fileID)
  try:
    with g.db:
      with g.db.cursor() as curs:
        curs.execute(
          """
            SELECT location FROM subfiles, file, account WHERE
            subfiles.fid = file.fid AND subfiles.uid = account.uid AND account.username = %(username)s AND subfiles.fid = %(fileID)s
          """,
          { 'username': g.username, 'fileID': fileID }
        )
        if curs.rowcount == 1:
          location = curs.fetchone()[0]
          current_app.logger.info('Location found at %s', location)
          if str.startswith(location, 'nginx:'):
            resp = Response('', status=200, mimetype='text/plain')
            resp.headers['X-Accel-Redirect'] = location[6:]
          elif str.startswith(location, 'apache:'):
            resp = Response('', status=200, mimetype='text/plain')
            resp.headers['X-Sendfile'] = location[7:]
          elif str.startswith(location, 'file:'):
            resp = send_file(location[5:])
          else:
            resp = redirect(location, code=302)
        else:
          current_app.logger.info('Location not found')
          resp = Response('', status=404, mimetype='text/plain')
  except psycopg2.OperationalError as err: # pragma: no cover
    current_app.log.error('DB error while locating: %s', str(err).replace("\n","\\n"))
    resp = Response('', status = 404)
  return resp

def deleteFile(fileID, endFileID = None):
  if not endFileID:
    endFileID=fileID
  current_app.logger.info('Delete file request: [ %s .. %s]', fileID, endFileID)
  try:
    with g.db:
      with g.db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as curs:
        curs.execute(
          """
            DELETE FROM subfiles USING file WHERE subfiles.uid IN 
            (SELECT uid FROM account where username = %(username)s) AND
            subfiles.fid between %(fileID)s AND %(endFileID)s AND
            subfiles.fid = file.fid
            RETURNING file.name, file.fid
          """,
          { 'username': g.username, 'fileID': fileID, 'endFileID': endFileID }
        )
        fileList = curs.fetchall()
        for f in fileList:
          current_app.logger.info('Deleted file %s with fid %s', f['name'], f['fid'])
        resp = Response('', status = 204)
  except psycopg2.OperationalError as err: # pragma: no cover
    current_app.logger.error('DB error deleting file IDs: %s', str(err).replace("\n","\\n"))
    resp = Response('', status = 404)
  return resp

def listFiles():
  try:
    startFileID = int(request.args.get('startfileid', 0))
    maxFiles    = int(request.args.get('maxfile', current_app.config['SDTP']['maxFiles']))
    maxFiles    = min(maxFiles, current_app.config['SDTP']['maxFiles'])
  except ValueError as err:
    current_app.logger.error('Error converting to integer: %s', str(err).replace("\n","\\n"))
    return Response('', status = 400)

  tags = [ k + '=' + v for k,v in request.args.items() if k not in ['startfileid', 'maxfile'] ]

  # Implement division operator from example at https://studytonight.com/dbms/division-operator.php
  # First we get all subscribed files
  # Then we create a cross product with tags limited by user request (or null if no limits by user)
  # Then we find all files that don't have the required tags
  # Finally we find all files that are not in the list of files missing required tags
  current_app.logger.info('Listing files with %s tags: %s', len(tags), ','.join(tags))
  tagLimit = [ 'SELECT null AS tag' ]
  for tag in tags:
    tagLimit.append('SELECT %s AS tag')
  tagQuery = ' union all '.join(tagLimit)

  current_app.logger.debug('Tag limit query is: %s', tagQuery)

  query = """
  SELECT fid AS fileid, name, checksum, size, TO_CHAR(expires, 'YYYY-MM-DD') as expires, extra FROM file WHERE fid in (
    SELECT fid FROM subfiles, account WHERE subfiles.uid = account.uid AND account.username = %s AND fid not in (
      SELECT * FROM (
        SELECT DISTINCT(fid) FROM (
          SELECT fid, tag FROM (
            SELECT fid FROM subfiles, account WHERE account.username = %s AND subfiles.uid = account.uid
          ) AS first_alias, ({}) AS second_alias
        ) AS files_and_tags WHERE NOT EXISTS (
          SELECT fid, tag FROM filetags WHERE files_and_tags.fid = filetags.fid AND (files_and_tags.tag IS NULL OR files_and_tags.tag = filetags.tag)
        )
      ) AS exclude_file WHERE exclude_file.fid = subfiles.fid
    ) AND subfiles.fid > %s ORDER BY fid LIMIT %s
  ) ORDER BY fid 
  """.format(tagQuery)

  queryParameters = [ g.username, g.username ] + tags + [ startFileID, maxFiles ]

  current_app.logger.debug('Final query is %s with params %s', query.replace("\n","\\n"), ','.join(str(x) for x in queryParameters))

  try:
    with g.db:
      with g.db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as curs:
        curs.execute(query, queryParameters)
        fileList = curs.fetchall()
        current_app.logger.info('Returning %s files', len(fileList))
        for f in fileList:
          if not f['extra']:
            del f['extra']
          else:
            f['extra'] = json.loads(f['extra'])
          curs.execute('SELECT tag FROM filetags WHERE fid = %(fid)s', { 'fid': f['fileid'] })
          fileTags = curs.fetchall()
          f['tags'] = {}
          for tag in fileTags:
            kv = tag['tag'].split('=', 1)
            f['tags'][kv[0]] = kv[1]
        return jsonify({ 'files': fileList })
  except psycopg2.OperationalError as err: # pragma: no cover
    current_app.logger.error('DB error: ', str(err).replace("\n","\\n"))
    return Response('', 500)
    
def storeFile():
  current_app.logger.info('Request to store file')
  if g.role not in [ 'provider', 'admin' ]:
    current_app.logger.info('Role is not an admin or provider')
    return Response('', status = 403)
  try:
    schema = Schema( 
      { 
        'files' : [ {
          'name':     str,
          'location': str,
          'checksum': str,
          'size':     lambda n: n >= 0,
          Optional('expires', default = datetime.fromtimestamp(current_app.config['SDTP']['expiration'] + int(time.time()))): Or(
            And(int, Use(lambda n: datetime.fromtimestamp(n))),
            And(str, Use(lambda n: datetime.fromisoformat(n)))
          ),
          Optional('tags',  default = {}): { str: str },
          Optional('extra', default = None): object,
          Optional('callback', default = None): str
        } ]
      }
    )
    fileList = schema.validate(request.get_json(force=True, silent=True))
  except SchemaError as err:
    current_app.logger.error('Parsing request failed: %s', str(err).replace("\n","\\n"))
    return Response('', status = 400)

  try:
    with g.db:
      with g.db.cursor() as curs:
        for file in fileList['files']:
          current_app.logger.debug('Working on file %s', file['name'])
          fileTags = file.pop('tags')
          if file['extra']:
            file['extra'] = json.dumps(file['extra'])
          curs.execute(
            """
              INSERT INTO file (name, location, checksum, size, expires, extra, callback) 
              VALUES (%(name)s, %(location)s, %(checksum)s, %(size)s, %(expires)s, %(extra)s, %(callback)s) RETURNING fid
            """,
            file
          )
          fid = curs.fetchone()[0]
          for k,v in fileTags.items():
            curs.execute("INSERT INTO filetags (fid, tag) VALUES %s", [(fid, k + '=' + v)])
          # Implement division operator similar to example at https://studytonight.com/dbms/division-operator.php
          # This is similar to the above division operator but simpler
          # First list all tags in this file as a single column table
          # Next select all subscription IDs which have tags not listed in the above table
          # Next select all subscription IDs not in the above list of subscriptions
          # Finally insert the fileID for this file with the uid from the above subscriptions into subfiles table

          # For each tag in file create 'select %s as tag' and then join them togehter with 'union all'
          # End result is 'select %s as tag  union all select %s as tag ...' for each tag + 1
          # tagLimit = [ 'SELECT %s AS tag' ]
          queryParams = [ k + '=' + v for k,v in fileTags.items() ]
          queryParams.insert(0, '')
          queryParams.insert(0, fid)
          tagLimit = [ 'SELECT %s AS tag' ] * ( len(queryParams)-1)
          query = """
              INSERT INTO subfiles
                SELECT uid, %s as fid FROM subscription WHERE sid NOT IN (
                  SELECT sid FROM subscription WHERE tag NOT IN (
                    {}
                  )
                )
              ON CONFLICT DO NOTHING
          """.format(' UNION ALL '.join(tagLimit))
          #for k,v in queryParams:
          #  tagLimit.append('SELECT %s AS tag')
          current_app.logger.debug('Query is %s', query.replace("\n","\\n"))
          current_app.logger.debug('Query parameters are %s', ','.join(str(x) for x in queryParams))

          curs.execute('SELECT count(*) FROM subfiles WHERE uid=1')
          current_app.logger.debug('Admin has %s subfiles before', curs.fetchone()[0])

          curs.execute(query, queryParams)
          curs.execute('SELECT count(*) FROM subfiles WHERE uid=1')
          current_app.logger.debug('Admin has %s subfiles after', curs.fetchone()[0])
          current_app.logger.info('Inserted file %s with fid %s', file['name'], fid)
        return Response('', status = 204)
  except psycopg2.OperationalError as err: # pragma: no cover
    current_app.logger.error('DB error: ', str(err).replace("\n","\\n"))
    return Response('', 500)
