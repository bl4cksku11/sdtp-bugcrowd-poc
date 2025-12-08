from flask    import Response
from flask    import g
from flask    import current_app
from flask    import jsonify
from flask    import request
from datetime import timedelta

import psycopg2

def validateAlias(alias: str) -> bool:
  if alias is None:
    return True
  else:
    # verify string will fit in postgres table and potentially add other validation checks here
    return len(alias) < 256

def registerAccount():
  current_app.logger.info('Register User request')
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
          curs.execute("INSERT INTO account (username, role, expiration) VALUES (%(username)s, 'admin', %(expiration)s)", { 'username': g.username, 'expiration':  current_app.config['SDTP']['expiration']})
      resp = Response('', status = 204)
  except psycopg2.OperationalError as err: # pragma: no cover
    current_app.logger.error('DB error registering accounts: %s', str(err).replace("\n","\\n"))
    resp = Response('', status = 503)
  return resp

def listPendingAccounts():
  current_app.logger.info('Listing pending accounts')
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
    current_app.logger.info('Permission denied. Requesting user needs to be admin or provider')
    resp = Response('', status = 403)
  return resp

def delPendingAccount(uid):
  current_app.logger.info('Deleting pending account %s', uid)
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
    current_app.logger.info('Role is not in admin or provider')
    resp = Response('', status = 403)
  return resp

def movePendingAccount(uid):
  current_app.logger.info('Moving uid %s to active', uid)
  if request.args.get('role') not in ['admin', 'provider', 'subscriber', 'metrics']:
    current_app.logger.info('Unknown role requested: %s', request.args.get('role'))
    return Response('', status = 400)
  if g.role not in ['admin', 'provider']:
    current_app.logger.info('Role is not an admin or provider')
    return Response('', status = 403)
  if g.role == 'provider' and request.args.get('role') != 'subscriber':
    current_app.logger.info('Requesting user is not allowed to create accounts with role %s', request.args.get('role'))
    return Response('', status = 403)
  alias = request.args.get('alias')
  if not validateAlias(alias):
    current_app.logger.info('Invalid alias: %s', alias)
    return Response('', status = 403)
  if 'expiration' in current_app.config['SDTP'] and not isinstance(current_app.config['SDTP']['expiration'], int) :
    current_app.logger.info('expiration must be a positive integer')
    return Response('', status = 400)
  expiration = request.args.get('expiration', default=current_app.config['SDTP']['expiration'])
  if not expiration > 0:
    current_app.logger.info('expiration must be a positive integer')
    return Response('', status = 400)
  try:
    with g.db:
      with g.db.cursor() as curs:
        current_app.logger.debug('Creating account')
        curs.execute(
          """
          INSERT INTO account (username, role, alias, expiration) VALUES (
            (SELECT username FROM pending_accounts WHERE uid = %(uid)s),
            %(role)s,
            %(alias)s,
            %(expiration)s
          )
          """,
          { 'uid': uid, 'role': request.args.get('role'), 'alias': alias, 'expiration': expiration }
        )
        curs.execute("DELETE FROM pending_accounts WHERE uid = %(uid)s", { 'uid': uid })
    return Response('', status = 204)
  except psycopg2.OperationalError as err: # pragma: no cover
    current_app.logger.error('DB error: %s', str(err).replace("\n","\\n"))
    return Response('', status = 500)
