from flask import Response
from flask import g
from flask import current_app
from flask import jsonify

import psycopg2

def listAccounts():
  current_app.logger.info('User %s is requesting account list', g.username)
  if g.role not in ['admin', 'provider']:
    current_app.logger.info('Role %s is not an admin or provider', g.role)
    return Response('', status=403)
  try:
    with g.db:
      with g.db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as curs:
        curs.execute("SELECT uid, username, role FROM account")
        return jsonify(curs.fetchall())
  except psycopg2.OperationalError as err: # pragma: no cover
    current_app.logger.error('DB error: %s', str(err).replace("\n", "\\n"))
    return Response('', status = 500)

def deleteAccount(uid):
  current_app.logger.info('User %s is requesting delete of user %s', g.username, uid)
  if g.role not in ['admin', 'provider']:
    current_app.logger.info('Role %s is not an admin or provider', g.role)
    return Response('', status=403)
  try:
    if g.role == 'provider':
      with g.db:
        with g.db.cursor() as curs:
          curs.execute("DELETE FROM account WHERE uid=%(uid)s AND role='subscriber'", { 'uid': uid })
          # Ugly but assume if nothing was deleted it was because role wasn't subscriber rather than uid doesn't exist
          if curs.rowcount != 1:
            return Response('', status = 403)
          else:
            return Response('', status = 204)
    else:
      with g.db:
        with g.db.cursor() as curs:
          curs.execute("DELETE FROM account WHERE uid=%(uid)s", { 'uid': uid })
      return Response('', status = 204)
  except psycopg2.OperationalError as err: # pragma no cover
    current_app.logger.error('DB error: %s', str(err).replace("\n","\\n"))
    return Response('', status = 500)      
