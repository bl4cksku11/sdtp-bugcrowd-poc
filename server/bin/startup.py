from flask import Blueprint
from flask import Flask
from flask import g
from flask import has_request_context
from flask import request
from flask import Response
from flask import jsonify

from flask_sqlalchemy import SQLAlchemy

import flask_migrate
from flask_migrate    import Migrate

import logging
import yaml
import uuid
import zlib

import psycopg2

import logger
import endpoint
import cleanup
import version

app = Flask(__name__)

with app.open_resource('../conf/sdtp.yaml') as fp:
  app.config['SDTP'] = yaml.safe_load(fp)

app.logger.setLevel(app.config['SDTP']['logLevel'])

app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql:///?service=sdtp'

dbAlchemy = SQLAlchemy(app)
migrate = Migrate(app, dbAlchemy)

db = None

with app.app_context():
  flask_migrate.upgrade('../db/')
  cleanup.setupCleanup(app.config['SDTP']['cleanup'], app.config['SDTP']['cleanupLimit'], app.config['SDTP']['logLevel'])

apiV1 = Blueprint('v1', __name__, url_prefix=app.config['SDTP']['prefix'])

def getRole():
  with g.db as conn:
    with conn.cursor() as cur:
      cur.execute("SELECT role FROM account WHERE username = %s", [g.username])
      if cur.rowcount == 1:
        g.role = cur.fetchone()[0]
      else:
        raise RuntimeError('No role found for {user}'.format(user=g.username))

##
# Setup request ID
##
@apiV1.before_request
def requestID():
  if request.headers.get('Request-ID'):
    g.requestID = request.headers.get('Request-ID')
  else:
    g.requestID = uuid.uuid4()

##
# Extract a DB connection from the pool and assign to this request
##
@apiV1.before_request
def getDB():
  global db
  app.logger.debug('Request Received. Assigning DB handle')
  if db is None:
    db = psycopg2.connect(service='sdtp')
  try:
    with db as conn:
      with conn.cursor() as cur:
        cur.execute('SELECT 1')
  except (psycopg2.errors.ConnectionException, psycopg2.errors.AdminShutdown, psycopg2.InterfaceError) as err:
    db = psycopg2.connect(service='sdtp')
    with db as conn:
      with conn.cursor() as cur:
        cur.execute('SELECT 1')
  g.db = db

##
# Attach SDTP-TransactionID to the response header
##
@apiV1.after_request
def addRequestID(response):
  response.headers['SDTP-TransactionID'] = g.requestID
  return response

##
# Get Username and Role
##
@apiV1.before_request
def getUsername():
  app.logger.debug("Extracting username")
  if request.headers.get('Cert-UID'):
    g.username = request.headers.get('Cert-UID')
    g.realUser = g.username
    app.logger.debug('Endpoint is %s', request.endpoint)
    if request.endpoint != 'v1.registerAccount': # Account registrations don't have a role yet
      try:
        getRole()
        g.realRole = g.role
        # Check if admin role and allow impersonation
        if g.role == 'admin' and request.headers.get('SDTP-Impersonate-User'):
          g.username = request.headers.get('SDTP-Impersonate-User')
          if g.username.isdecimal():
            try:
              with g.db:
                with g.db.cursor() as curs:
                  curs.execute("SELECT username FROM account WHERE uid = %(uid)s",
                  { 'uid': g.username })
                  if curs.rowcount == 1:
                    g.username = curs.fetchone()[0]
                  else:
                    app.logger.error('Username for uid %s not found', g.username)
                    return Response('', status=400)
            except psycopg2.OperationalError as err: # pragma: no cover
              app.log.error('DB error while looking up username: %s', str(err).replace("\n","\\n"))
              return Response('', status = 400)
          getRole()
      except RuntimeError as err:
        app.logger.error(str(err).replace("\n", "\\n"))
        return Response('', status=403)
      app.logger.info("Role is (%s, %s)", g.role, g.realRole)
    app.logger.info("Username is (%s, %s)", g.username, g.realUser)
  else:
    app.logger.debug("No username supplied")
    return Response('', status=401)

##
# Check request body length and decode gzip-encoded requests.
##
@apiV1.before_request
def decodeRequestBody():
  max = app.config['SDTP'].get('maxUpload', 10485760)
  if request.content_length is not None and request.content_length > max:
    app.logger.info("Request data too large, rejecting request")
    return Response('', status=413)

  cmpdata = request.get_data()
  if len(cmpdata) > max: # pragma: no cover
    app.logger.info("Request data too large, rejecting request")
    return Response('', status=413)

  enc = request.content_encoding
  if enc == 'gzip':
    app.logger.debug("Request has gzip-encoded body")
    dcomp = zlib.decompressobj(wbits=zlib.MAX_WBITS + 16)
    decdata = dcomp.decompress(cmpdata, max_length=max)
    if not dcomp.eof:
      app.logger.info("Decompressed request data too large, rejecting request")
      return Response('', status=413)

    request._cached_data = decdata
  elif enc is not None and enc != '':
    app.logger.info("Rejecting request with unknown Content-Encoding value: " + enc)
    return Response('', status=415)

@apiV1.route('/', methods=['GET'])
def status():
  rv = { 'server': 'running', 'version': version.VERSION }
  if g.get('username'):
    rv['user'] = g.username
  if g.get('role'):
    rv['role'] = g.role
  try:
    with g.db as conn:
      with conn.cursor() as cur:
        cur.execute("SELECT 1")
    rv['db'] = 'running'
  except psycopg2.OperationalError as err: # pragma: no cover
    app.logger.error('DB seems to be down: %s', str(err).replace("\n","\\n"))
    rv['db'] = 'down'
  return jsonify(rv)

apiV1.add_url_rule('/files',                              'listFiles',  endpoint.files.listFiles,  methods=['GET'])
apiV1.add_url_rule('/files/<int:fileID>',                 'getFile',    endpoint.files.getFile,    methods=['GET'])
apiV1.add_url_rule('/files/<int:fileID>',                 'deleteFile', endpoint.files.deleteFile, methods=['DELETE'])
apiV1.add_url_rule('/files/<int:fileID>-<int:endFileID>', 'deleteFile', endpoint.files.deleteFile, methods=['DELETE'])
apiV1.add_url_rule('/files',                              'storeFile',  endpoint.files.storeFile,  methods=['PUT'])

apiV1.add_url_rule('/register',           'registerAccount',     endpoint.register.registerAccount,     methods=['PUT'])
apiV1.add_url_rule('/register',           'listPendingAccounts', endpoint.register.listPendingAccounts, methods=['GET'])
apiV1.add_url_rule('/register/<int:uid>', 'delPendingAccount',   endpoint.register.delPendingAccount,   methods=['DELETE'])
apiV1.add_url_rule('/register/<int:uid>', 'movePendingAccount',  endpoint.register.movePendingAccount,  methods=['PATCH'])

apiV1.add_url_rule('/accounts',           'listAccounts',  endpoint.accounts.listAccounts,  methods=['GET'])
apiV1.add_url_rule('/accounts/<int:uid>', 'deleteAccount', endpoint.accounts.deleteAccount, methods=['DELETE'])

apiV1.add_url_rule('/accounts/<int:uid>/subscriptions',            'listSubscriptions',  endpoint.subscriptions.listSubscriptions,  methods=['GET'])
apiV1.add_url_rule('/accounts/<int:uid>/subscriptions',            'createSubscription', endpoint.subscriptions.createSubscription, methods=['PUT'])
apiV1.add_url_rule('/accounts/<int:uid>/subscriptions/<uuid:sid>', 'deleteSubscription', endpoint.subscriptions.deleteSubscription, methods=['DELETE'])

if hasattr(endpoint, 'metrics'):
  apiV1.add_url_rule('/metrics', 'metrics', endpoint.metrics.getMetrics, methods=['GET'])
else:
  app.logger.info("Failed to import prometheus_client module. The metrics endpoint is disabled")

app.register_blueprint(apiV1)

# If the script is being run directly, setup up our server.
if __name__ == '__main__': # pragma: no cover
  app.run(host='::', port=8080, debug=True, use_evalex=False)
