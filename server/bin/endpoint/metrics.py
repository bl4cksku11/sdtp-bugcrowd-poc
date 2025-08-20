from flask             import Response
from flask             import g
from flask             import current_app
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST, REGISTRY, Gauge
from contextlib        import suppress

#
# Remove the platform and process collectors included by default
# https://github.com/prometheus/client_python/issues/414
#
for name in list(REGISTRY._names_to_collectors.values()):
  with suppress(KeyError):
    REGISTRY.unregister(name)

fileList    = Gauge('sdtp_all_files',   'Number of files still tracked by SDTP')
staleList   = Gauge('sdtp_stale_files', 'Number of files no longer in any subscriber queue')
userPending = Gauge('sdtp_pending_files', 'Number of files pending to be acknowledged for user', ['username', 'alias'])

def getMetrics():
  if g.role not in ['admin', 'provider', 'metrics']:
    current_app.logger.info('Role is not an admin, provider, or metrics')
    return Response('', status=403)
  current_app.logger.info('Generating metrics')
  try:
    with g.db:
      with g.db.cursor() as curs:
        curs.execute('SELECT COUNT(*) FROM file')
        fileList.set(curs.fetchone()[0])
        curs.execute('SELECT COUNT(*) FROM file LEFT JOIN subfiles USING(fid) WHERE subfiles.fid IS NULL')
        staleList.set(curs.fetchone()[0])
        curs.execute('SELECT COUNT(fid), username, alias FROM account LEFT JOIN subfiles USING(uid) GROUP BY uid')
        results = curs.fetchall()
        for user in results:
          userPending.labels(username=user[1], alias=user[2]).set(user[0])
  except psycopg2.OperationalError as err: # pragma: no cover
    current_app.logger.error('DB error while generating metrics: %s', str(err).replace("\n","\\n"))
    return Response('', status = 404)
  resp = Response(generate_latest())
  resp.headers['Content-type'] = CONTENT_TYPE_LATEST
  return resp
