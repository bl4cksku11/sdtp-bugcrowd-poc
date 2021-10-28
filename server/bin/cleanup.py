import atexit
import logging
import psycopg2
import yaml

from apscheduler.schedulers.background import BackgroundScheduler
from flask.logging                     import default_handler

def cleanupDB():
  connection = psycopg2.connect('service=sdtp')
  with connection:
    with connection.cursor() as cursor:
      logging.getLogger().info('Running cleanup')
      cursor.execute("DELETE FROM pending_accounts WHERE expire_time < NOW()")
      cursor.execute("DELETE FROM file WHERE expires < NOW()")


def setupCleanup(interval):
  logging.getLogger().addHandler(default_handler)


  scheduler = BackgroundScheduler()
  scheduler.add_job(func=cleanupDB, trigger="interval", seconds=interval)
  scheduler.start()

  atexit.register(lambda: scheduler.shutdown())
