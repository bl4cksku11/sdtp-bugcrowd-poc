from flask import Response
from flask import request
from flask import g
from flask import current_app
from flask import jsonify

import psycopg2
import uuid

def listSubscriptions(uid):
  current_app.logger.info('User %s has requested subscription listing', g.username)
  if g.role not in ['admin','provider']:
    current_app.logger.info('Role %s not in admin or provider', g.role)
    return Response('', 403)
  try:
    with g.db:
      with g.db.cursor() as curs:
        curs.execute("SELECT sid, tag FROM subscription WHERE uid = %(uid)s", { 'uid': uid })
        subscriptions = {}
        while True:
          row = curs.fetchone()
          if not row:
            break
          current_app.logger.debug('Adding %s to %s', row[1], row[0])
          subscriptions.setdefault(row[0], {})
          if row[1] == "":
            subscriptions[row[0]][''] = ''
          else:
            keyValue = row[1].split('=')
            subscriptions[row[0]][keyValue[0]] = keyValue[1]
        return jsonify(subscriptions)
  except psycopg2.OperationalError as err: # pragma: no cover
    current_app.logger.error('DB error: ', str(err).replace("\n","\\n"))
    return Response('', 500)

def deleteSubscription(uid, sid):
  current_app.logger.info('User %s requested to delete subscription %s for %s', g.username, sid, uid)
  if g.role not in ['admin', 'provider']:
    current_app.logger.info('Role %s not in admin or provider', g.role)
    return Response('', 403)
  try:
    with g.db:
      with g.db.cursor() as curs:
        curs.execute("DELETE FROM subscription WHERE sid = %(sid)s AND uid = %(uid)s", { 'sid': str(sid), 'uid': uid })
        return Response('', 204)
  except psycopg2.OperationalError as err: # pragma: no cover
    current_app.logger.error('DB Error: ', str(err).replace("\n","\\n"))
    return Response('', 500)

def createSubscription(uid):
  current_app.logger.info('User %s has requested to create subscription for user %s', g.username, uid)
  if g.role not in ['admin', 'provider']:
    current_app.logger.info('Role %s not in  admin or provider', g.role)
    return Response('', 403)
  if len(request.args) == 0:
    current_app.logger.info('No query parameters with tags provided')
    return Response('', 400)
  try:
    with g.db:
      with g.db.cursor() as curs:
        sid = uuid.uuid4()
        for tag in request.args.keys():
          curs.execute(
            "INSERT INTO subscription (uid, sid,tag) VALUES (%(uid)s, %(sid)s, %(tag)s)",
            { 'uid': uid, 'sid': sid, 'tag': tag + '=' + request.args.get(tag) }
          )
        return Response('', 204)
  except psycopg2.OperationalError as err: # pragma: no cover
    current_app.logger.error('DB Error: ', str(err).replace("\n","\\n"))
    return Response('', 500)
