import atexit
import logging
import psycopg2
import yaml
import requests
import json
import time

from apscheduler.schedulers.background import BackgroundScheduler

def cleanupDB(queryLimit):
  connection = psycopg2.connect('service=sdtp')
  # Deleted all expired pending accounts
  with connection:
    with connection.cursor() as cursor:
      logging.getLogger('sdtp_cleanup').info('Running cleanup')
      cursor.execute("DELETE FROM pending_accounts WHERE expire_time < NOW()")

  # Get a list of all files that are expired along with a space separated list of UIDs still pending for file
  # If callback is not null call it and on success delete file
  # If callback is null delete file
  with connection:
    with connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
      cursor.execute(
        """
          SELECT fid
          FROM file f
          WHERE EXISTS (
            SELECT 1
            FROM subfiles s
            WHERE s.fid = f.fid
            HAVING COUNT(*) > 0 AND COUNT(*) FILTER (WHERE s.expires > NOW()) = 0
          )
          LIMIT %s FOR UPDATE SKIP LOCKED
        """, (queryLimit,)
      )
      fileIds = list(v['fid'] for v in cursor.fetchall())
      cursor.execute(
        """
          SELECT file.fid, name, EXTRACT(EPOCH FROM MAX(subfiles.expires))::INTEGER AS expires, callback, COALESCE(STRING_AGG(uid::text, ' '), '') as pending
          FROM file LEFT JOIN subfiles ON file.fid = subfiles.fid
          WHERE file.fid = ANY (%s)
          GROUP BY file.fid
        """, (fileIds,)
      )
      fileList1 = cursor.fetchall()
      cursor.execute(
        """
          SELECT file.fid, name, 0::INTEGER AS expires, callback, '' as pending
          FROM file WHERE NOT EXISTS (SELECT 1 FROM subfiles WHERE file.fid = subfiles.fid)
          LIMIT %s FOR UPDATE SKIP LOCKED
        """, (queryLimit,)
      )
      fileList2 = cursor.fetchall()
      # From https://stackoverflow.com/questions/11092511/list-of-unique-dictionaries
      fileList = list({v['fid']:v for v in fileList1 + fileList2 }.values())
      for f in fileList:
        try:
          f['pending'] = f['pending'].split()
          url = f.pop('callback')
          if url:
            response = requests.post(url, data = json.dumps(f))
            if response.status_code != 204:
              raise RuntimeError('Callback for {fid} failed with {code}. Keeping file around for next cleanup round'.format(fid=f['fid'], code=response.status_code))
            logging.getLogger('sdtp_cleanup').debug('Callback for %s succeeded. Deleting file', f['fid'])
          cursor.execute('DELETE FROM file WHERE fid = %(fid)s', f)
          logging.getLogger('sdtp_cleanup').info('Deleted %s with fid %s, pending fids %s, and expiration %s at %s', f['name'], f['fid'], ','.join(f['pending']), f['expires'], int(time.time()))
        except RuntimeError as err:
          logging.getLogger('sdtp_cleanup').error(str(err).replace("\n", "\\n"))
        except requests.exceptions.RequestException as err:
          logging.getLogger('sdtp_cleanup').error(str(err).replace("\n", "\\n"))


def setupCleanup(interval, queryLimit, logLevel):
  formatter = logging.Formatter('[%(asctime)s] [%(levelname)s] [] %(message)s')
  sh = logging.StreamHandler()
  sh.setFormatter(formatter)
  logging.getLogger('sdtp_cleanup').addHandler(sh)
  logging.getLogger('sdtp_cleanup').setLevel(logLevel)

  scheduler = BackgroundScheduler()
  scheduler.add_job(func=cleanupDB, args=[queryLimit], trigger="interval", seconds=interval)
  scheduler.start()

  atexit.register(lambda: scheduler.shutdown())
