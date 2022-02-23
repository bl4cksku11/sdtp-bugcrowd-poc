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

import psycopg2

try:
  from . import logger
  from . import endpoint
  from . import cleanup
except: #pragma: no cover
  import logger
  import endpoint
  import cleanup

app = Flask(__name__)

with app.open_resource('../conf/sdtp.yaml') as fp:
  app.config['SDTP'] = yaml.safe_load(fp)

app.logger.setLevel(app.config['SDTP']['logLevel'])

app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql:///?service=sdtp'

dbAlchemy = SQLAlchemy(app)
migrate = Migrate(app, dbAlchemy)

db = psycopg2.connect(service='sdtp')

with app.app_context():
  flask_migrate.upgrade('../db/')
  cleanup.setupCleanup(app.config['SDTP']['cleanup'], app.config['SDTP']['logLevel'])

apiV1 = Blueprint('v1', __name__, url_prefix='/sdtp/v1')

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
    app.logger.debug("Username is %s", g.username)
    app.logger.debug('Endpoint is %s', request.endpoint)
    if request.endpoint != 'v1.registerAccount': # Account registrations don't have a role yet
      with g.db as conn:
        with conn.cursor() as cur:
          cur.execute("SELECT role FROM account WHERE username = %s", [g.username])
          if cur.rowcount == 1:
            g.role = cur.fetchone()[0]
            app.logger.debug("Role is %s", g.role)
          else:
            app.logger.error("No role found for %s", g.username)
            return Response('', status=403)
  else:
    app.logger.debug("No username supplied")
    return Response('', status=401)

@apiV1.route('/', methods=['GET'])
def status():
  rv = { 'server': 'running' }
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

apiV1.add_url_rule('/metrics', 'metrics', endpoint.metrics.getMetrics, methods=['GET'])

app.register_blueprint(apiV1)

# If the script is being run directly, setup up our server.
if __name__ == 'main': # pragma: no cover
  app.run(host='0.0.0.0', port=8080, debug=True, use_evalex=False)
