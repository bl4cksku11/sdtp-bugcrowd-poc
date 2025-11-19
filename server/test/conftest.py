import pytest
from bin.startup import app, endpoint
import psycopg2
from psycopg2.extras import execute_values

def _clientPopulate(connection, fileexp):
  with connection.cursor() as curs:
    execute_values(
      curs,
      "INSERT INTO file (name, location, checksum, size) VALUES %s",
      [
        ('file1', 'nginx:/file1/location',  'md5:d41d8cd98f00b204e9800998ecf8427e', 0),
        ('file2', 'apache:/file2/location', 'md5:d41d8cd98f00b204e9800998ecf8427e', 0),
        ('file3', 'file:/etc/resolv.conf',  'md5:d41d8cd98f00b204e9800998ecf8427e', 0),
        ('file4', 'http://www.google.com',  'md5:d41d8cd98f00b204e9800998ecf8427e', 0)
      ]
    )
    execute_values(
      curs,
      "INSERT INTO filetags (fid, tag) VALUES %s",
      [
        (1, 'ESDT=MOD04'),
        (1, 'Collection=5'),
        (1, 'Type=Browse'),
        (2, 'ESDT=MOD04'),
        (2, 'Collection=6')
      ]
    )
    execute_values(
      curs,
      "INSERT INTO account (username, role) VALUES %s",
      [
        ('admin', 'admin'),
      ]
    )
    execute_values(
      curs,
      "INSERT INTO account (username, role, expiration) VALUES %s",
      [
        ('provider', 'provider', 3600),
        ('subscriber', 'subscriber', 3600),
        ('metrics', 'metrics', 3600)
      ]
    )
    execute_values(
      curs,
      "INSERT INTO subscription (sid, uid, tags) VALUES %s",
      [
        ('87462a7e-0474-4dfe-b31c-d0596670e0d3', 1, ['ESDT=MOD04']),
        ('f561d3bd-b48b-4b24-bb1c-7eea0218dc67', 2, ['Collection=6']),
        ('5123301a-9d02-4daa-bb4a-2f678c3053ff', 3, ['ESDT=MOD04', 'Collection=5']),
      ]
    )
    execute_values(
      curs,
      "INSERT INTO subfiles (uid, fid, expires) VALUES %s",
      [
        (1,1, fileexp + ' 15:20:00'),
        (1,2, fileexp + ' 15:20:01'),
        (2,2, fileexp + ' 15:20:01'),
        (3,1, fileexp + ' 15:20:00'),
        (3,2, fileexp + ' 15:20:01'),
        (3,3, fileexp + ' 15:20:03'),
        (3,4, fileexp + ' 15:20:04')
      ]
    )
    execute_values(
      curs,
      "INSERT INTO pending_accounts (username, create_time, expire_time) VALUES %s",
      [
        ('user1', '1970-01-01 00:00:00', '1970-01-01 00:00:01'),
        ('user2', '1970-01-01 00:00:01', '1970-01-01 00:00:02'),
        ('user3', '1970-01-01 00:00:00', '2099-12-31 00:00:00')
      ]
    )

@pytest.fixture(scope = 'module')
def pastclient():
  a = app

  connection = psycopg2.connect('service=sdtp')
  with connection:
    _clientPopulate(connection, '1970-07-02')
  connection.close()

  yield a.test_client()

  connection = psycopg2.connect('service=sdtp')
  with connection:
    with connection.cursor() as curs:
      curs.execute("TRUNCATE TABLE pending_accounts, subfiles, subscription, account, filetags, file RESTART IDENTITY")
  connection.close()

@pytest.fixture(scope = 'module')
def client():
  a = app

  connection = psycopg2.connect('service=sdtp')
  with connection:
    _clientPopulate(connection, '2099-07-02')
  connection.close()

  yield a.test_client()

  connection = psycopg2.connect('service=sdtp')
  with connection:
    with connection.cursor() as curs:
      curs.execute("TRUNCATE TABLE pending_accounts, subfiles, subscription, account, filetags, file RESTART IDENTITY")
  connection.close()

@pytest.fixture()
def noPromClient():
  import sys, os
  os.system('apt purge python3-prometheus-client -y')
  del sys.modules['bin.startup']
  del sys.modules['endpoint.metrics']
  del sys.modules['endpoint']
  del sys.modules['prometheus_client']
  from bin.startup import app

  yield app.test_client()

  os.system('apt install --no-install-recommends -y python3-prometheus-client')
  del sys.modules['bin.startup']
  del sys.modules['endpoint']
  from bin.startup import app