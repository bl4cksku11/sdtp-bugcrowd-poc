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
            filename = location.split('/')[-1]
            resp.headers['X-Filename'] = filename
            resp.headers['Content-Description'] = 'File Transfer'
            resp.headers['Content-Type'] = 'application/octet-stream'
            resp.headers['Content-Disposition'] = 'attachment; filename=%s' % filename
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

SELECT_FILES = """
SELECT f.fid AS fileid, f.name AS name, f.checksum AS checksum, f.size AS size, TO_CHAR(sf.expires, 'YYYY-MM-DD') AS expires, f.extra AS extra 
FROM file AS f 
  INNER JOIN subfiles AS sf ON f.fid = sf.fid 
  {tags}
WHERE
      sf.uid = (SELECT uid FROM account WHERE username = %s) 
  AND f.fid > %s
  AND sf.expires > now()
ORDER BY f.fid ASC 
LIMIT %s
"""

TAG_JOIN = "INNER JOIN filetags AS ft{index} ON (f.fid = ft{index}.fid AND ft{index}.tag = %s)\n  "

def listFiles():
  try:
    startFileID = int(request.args.get('startfileid', 0))
    maxFiles    = int(request.args.get('maxfile', current_app.config['SDTP']['maxFiles']))
    maxFiles    = min(maxFiles, current_app.config['SDTP']['maxFiles'])
  except ValueError as err:
    current_app.logger.error('Error converting to integer: %s', str(err).replace("\n","\\n"))
    return Response('', status = 400)

  tagJoinStr = ''
  queryParams = []

  for index, item in enumerate(request.args.items()):
    k,v = item
    if k not in ['startfileid', 'maxfile']:
      queryParams.append(k + '=' + v)
      tagJoinStr += TAG_JOIN.format(index=index)

  current_app.logger.info('Listing files with %s tags: %s', len(queryParams), ','.join(queryParams))
  
  query = SELECT_FILES.format(tags=tagJoinStr)
  queryParams.extend([g.username, startFileID, maxFiles])

  current_app.logger.debug('Final query is %s with params %s', query.replace("\n","\\n"), ','.join(str(x) for x in queryParams))

  try:
    with g.db:
      with g.db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as curs:
        curs.execute(query, queryParams)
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
    current_app.logger.error('DB error: %s', str(err).replace("\n","\\n"))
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
          Optional('expires', default = None): Or(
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
              INSERT INTO file (name, location, checksum, size, extra, callback) 
              VALUES (%(name)s, %(location)s, %(checksum)s, %(size)s, %(extra)s, %(callback)s) RETURNING fid
            """,
            file
          )
          fid = curs.fetchone()[0]
          for k,v in fileTags.items():
            curs.execute("INSERT INTO filetags (fid, tag) VALUES %s", [(fid, k + '=' + v)])
          
          curs.execute('SELECT count(*) FROM subfiles WHERE uid=1')
          current_app.logger.debug('Admin has %s subfiles before', curs.fetchone()[0])

          
          queryParams = [ k + '=' + v for k,v in fileTags.items() ]
          # We use the formula MIN(config expiration, account expiration) + NOW() as the expires field in the subfiles table
          # if the expires attribute isn't set for the file by the user.  If the default expiration is not set for an account
          # and the user does not specify the expires attribute, the value of config expiration + NOW() will be used.
          if file['expires'] is None:
            query = """
                INSERT INTO subfiles
                  SELECT distinct(s.uid), %(fid)s as fid, LEAST(%(expires)s, a.expiration) * INTERVAL '1 second' + CURRENT_TIMESTAMP as expires
                  FROM subscription s join account a
                  ON s.uid = a.uid
                  WHERE s.tags <@ %(tags)s::VARCHAR[];
            """
            current_app.logger.debug('Query is %s', query.replace("\n","\\n"))
            current_app.logger.debug('Query parameters are %s, %s, %s', fid, current_app.config['SDTP']['expiration'], ','.join(str(x) for x in queryParams))
            curs.execute(query, { 'fid': fid, 'tags': queryParams, 'expires': current_app.config['SDTP']['expiration']})
          else:
            query = """
                INSERT INTO subfiles
                  SELECT distinct(s.uid), %(fid)s as fid, %(expires)s as expires
                  FROM subscription s join account a
                  ON s.uid = a.uid
                  WHERE s.tags <@ %(tags)s::VARCHAR[];
            """
            current_app.logger.debug('Query is %s', query.replace("\n","\\n"))
            current_app.logger.debug('Query parameters are %s, %s, %s', fid, file['expires'], ','.join(str(x) for x in queryParams))
            curs.execute(query, { 'fid': fid, 'tags': queryParams, 'expires': file['expires']})

          curs.execute('SELECT count(*) FROM subfiles WHERE uid=1')
          current_app.logger.debug('Admin has %s subfiles after', curs.fetchone()[0])
          current_app.logger.info('Inserted file %s with fid %s', file['name'], fid)
        return Response('', status = 204)
  except psycopg2.OperationalError as err: # pragma: no cover
    current_app.logger.error('DB error: ', str(err).replace("\n","\\n"))
    return Response('', 500)
