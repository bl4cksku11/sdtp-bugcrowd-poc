from flask    import Response
from flask    import g
from flask    import current_app
from flask    import jsonify
from flask    import request
from datetime import timedelta

import psycopg2

def registerAccount():
  current_app.logger.info('Request to register user %s', g.username)
  try:
    with g.db:
      with g.db.cursor() as curs:
        curs.execute("SELECT count(*) FROM account")
        if curs.fetchone()[0] !=0:
          curs.execute(
            """
            INSERT INTO pending_accounts (create_time, expire_time, username) VALUES (now(), now() + %(expiration)s, %(username)s) ON CONFLICT (username) DO NOTHING
            """,
            { 'username': g.username, 'expiration': timedelta(seconds = current_app.config['SDTP']['registerExpiration']) }
          )
        else:
          current_app.logger.info('No accounts exist. Assuming first account is admin')
          curs.execute("INSERT INTO account (username, role) VALUES (%(username)s, 'admin')", { 'username': g.username })
      resp = Response('', status = 204)
  except psycopg2.OperationalError as err: # pragma: no cover
    current_app.logger.error('DB error registering accounts: %s', str(err).replace("\n","\\n"))
    resp = Response('', status = 503)
  return resp

def listPendingAccounts():
  current_app.logger.info('Listing pending accounts for user %s', g.username)
  if g.role in ['admin', 'provider']:
    try:
      with g.db:
        with g.db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as curs:
          curs.execute("""
            SELECT uid, username FROM pending_accounts ORDER BY username ASC
          """)
          return jsonify(curs.fetchall())
    except psycopg2.OperationalError as err: # pragma: no cover
      current_app.logger.error('DB error getting list of pending accounts: %s', str(err).replace("\n","\\n"))
      resp = Response('', status = 503)
  else:
    current_app.logger.info('User role is %s but needs to be admin or provider', g.role)
    resp = Response('', status = 403)
  return resp

def delPendingAccount(uid):
  current_app.logger.info('User %s is deleting pending account %s', g.username, uid)
  if g.role in ['admin', 'provider']:
    try:
      with g.db:
        with g.db.cursor() as curs:
          curs.execute("""
            DELETE FROM pending_accounts WHERE uid = %(uid)s
            """,
            { 'uid': uid }
          )
          resp = Response('', status = 204)
    except psycopg2.OperationalError as err: # pragma: no cover
      current_app.logger.error('DB error: %s', str(err).replace("\n","\\n"))
      resp = Response('', status = 503)
  else:
    current_app.logger.info('Role %s is not in admin or provider', g.role)
    resp = Response('', status = 403)
  return resp

def movePendingAccount(uid):
  current_app.logger.info('User %s is moving uid %s to active', g.username, uid)
  if request.args.get('role') not in ['admin', 'provider', 'subscriber']:
    current_app.logger.info('Unknown role requested: %s', request.args.get('role'))
    return Response('', status = 400)
  if g.role not in ['admin', 'provider']:
    current_app.logger.info('Role %s is not an admin or provider', g.role)
    return Response('', status = 403)
  if g.role == 'provider' and request.args.get('role') != 'subscriber':
    current_app.logger.info('Role %s is not allowed to create accounts with role %s', g.role, request.args.get('role'))
    return Response('', status = 403)
  try:
    with g.db:
      with g.db.cursor() as curs:
        current_app.logger.debug('Creating account')
        curs.execute(
          """
          INSERT INTO account (username, role) VALUES (
            (SELECT username FROM pending_accounts WHERE uid = %(uid)s),
            %(role)s
          )
          """,
          { 'uid': uid, 'role': request.args.get('role') }
        )
        curs.execute("DELETE FROM pending_accounts WHERE uid = %(uid)s", { 'uid': uid })
    return Response('', status = 204)
  except psycopg2.OperationalError as err: # pragma: no cover
    current_app.logger.error('DB error: %s', str(err).replace("\n","\\n"))
    return Response('', status = 500)
