import pytest
from bin.startup import app
import psycopg2
from psycopg2.extras import execute_values

@pytest.fixture(scope = 'module')
def pastclient():
  a = app

  connection = psycopg2.connect('service=sdtp')
  with connection:
    with connection.cursor() as curs:
      execute_values(
        curs,
        "INSERT INTO file (name, location, checksum, size, expires) VALUES %s",
        [
          ('file1', 'nginx:/file1/location',  'md5:d41d8cd98f00b204e9800998ecf8427e', 0, '1970-07-02 15:20:00'),
          ('file2', 'apache:/file2/location', 'md5:d41d8cd98f00b204e9800998ecf8427e', 0, '1970-07-02 15:20:01'),
          ('file3', 'file:/etc/resolv.conf',  'md5:d41d8cd98f00b204e9800998ecf8427e', 0, '1970-07-02 15:20:02'),
          ('file4', 'http://www.google.com',  'md5:d41d8cd98f00b204e9800998ecf8427e', 0, '1970-07-02 15:20:03')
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
          ('provider', 'provider'),
          ('subscriber', 'subscriber')
        ]
      )
      execute_values(
        curs,
        "INSERT INTO subscription (sid, uid, tag) VALUES %s",
        [
          ('87462a7e-0474-4dfe-b31c-d0596670e0d3', 1, ''),
          ('f561d3bd-b48b-4b24-bb1c-7eea0218dc67', 2, 'Collection=6'),
          ('5123301a-9d02-4daa-bb4a-2f678c3053ff', 3, 'ESDT=MOD04'),
          ('5123301a-9d02-4daa-bb4a-2f678c3053ff', 3, 'Collection=5'),
        ]
      )
      execute_values(
        curs,
        "INSERT INTO subfiles (uid, fid) VALUES %s",
        [
          (1,1),
          (1,2),
          (2,2),
          (3,1),
          (3,2),
          (3,3),
          (3,4)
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
  connection.close()

  yield a.test_client()

  connection = psycopg2.connect('service=sdtp')
  with connection:
    with connection.cursor() as curs:
      curs.execute("TRUNCATE TABLE pending_accounts, subfiles, subscription, account, filetags, file RESTART IDENTITY")

@pytest.fixture(scope = 'module')
def client():
  a = app

  connection = psycopg2.connect('service=sdtp')
  with connection:
    with connection.cursor() as curs:
      execute_values(
        curs,
        "INSERT INTO file (name, location, checksum, size, expires) VALUES %s",
        [
          ('file1', 'nginx:/file1/location',  'md5:d41d8cd98f00b204e9800998ecf8427e', 0, '2099-07-02 15:20:00'),
          ('file2', 'apache:/file2/location', 'md5:d41d8cd98f00b204e9800998ecf8427e', 0, '2099-07-02 15:20:01'),
          ('file3', 'file:/etc/resolv.conf',  'md5:d41d8cd98f00b204e9800998ecf8427e', 0, '2099-07-02 15:20:02'),
          ('file4', 'http://www.google.com',  'md5:d41d8cd98f00b204e9800998ecf8427e', 0, '2099-07-02 15:20:03')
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
          ('provider', 'provider'),
          ('subscriber', 'subscriber')
        ]
      )
      execute_values(
        curs,
        "INSERT INTO subscription (sid, uid, tag) VALUES %s",
        [
          ('87462a7e-0474-4dfe-b31c-d0596670e0d3', 1, ''),
          ('f561d3bd-b48b-4b24-bb1c-7eea0218dc67', 2, 'Collection=6'),
          ('5123301a-9d02-4daa-bb4a-2f678c3053ff', 3, 'ESDT=MOD04'),
          ('5123301a-9d02-4daa-bb4a-2f678c3053ff', 3, 'Collection=5'),
        ]
      )
      execute_values(
        curs,
        "INSERT INTO subfiles (uid, fid) VALUES %s",
        [
          (1,1),
          (1,2),
          (2,2),
          (3,1),
          (3,2),
          (3,3),
          (3,4)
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
  connection.close()

  yield a.test_client()

  connection = psycopg2.connect('service=sdtp')
  with connection:
    with connection.cursor() as curs:
      curs.execute("TRUNCATE TABLE pending_accounts, subfiles, subscription, account, filetags, file RESTART IDENTITY")
