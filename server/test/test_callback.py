import time
import pytest
import bin.startup
import psycopg2
import datetime
from flask import json

def test_put_file(pastclient):
  db = psycopg2.connect(service='sdtp')
  response = pastclient.put('/sdtp/v1/files',
    headers = { 'Cert-UID': 'provider' },
    data = json.dumps({ 'files': [
      {
        'name':     'goodCallback',
        'location': 'http://google.com',
        'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
        'size':     0,
        'expires':  15780001,
        'tags': { 'Collection': '6', 'ESDT': 'MOD04' },
        'extra': 'some data',
        'callback': 'http://localhost/'
      },
      {
        'name':     'badCallback',
        'location': 'http://google.com',
        'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
        'size':     0,
        'expires':  15780001,
        'tags': { 'Collection': '6', 'ESDT': 'MOD04' },
        'extra': 'some data',
        'callback': 'http://foo/'
      },
      {
        'name':     'badReturn',
        'location': 'http://google.com',
        'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
        'size':     0,
        'expires':  15780001,
        'tags': { 'Collection': '6', 'ESDT': 'MOD04' },
        'extra': 'some data',
        'callback': 'http://localhost/badReturn'
      }
    ]})
  )
  assert response.status_code == 204
  time.sleep(7)
  with open('/builds/body.log', 'r+') as file:
    data = file.read()
    file.truncate(0)
  jsdata = json.loads(data.replace("\\x22", '"'))
  assert jsdata == {'expires': 15780001, 'fid': 5, 'name': 'goodCallback', 'pending': ['1', '2']}
  with db:
    with db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as curs:
      curs.execute('SELECT * FROM FILE')
      files = curs.fetchall()
  assert [dict(row) for row in files] == [
    {
      'callback': 'http://foo/',
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  datetime.datetime(1970, 7, 2, 15, 20, 1),
      'extra':    '"some data"',
      'fid':      6,
      'location': 'http://google.com',
      'name':     'badCallback',
      'size':     0
    },
    {
      'name':     'badReturn',
      'location': 'http://google.com',
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'size':     0,
      'expires':  datetime.datetime(1970, 7, 2, 15, 20, 1),
      'callback': 'http://localhost/badReturn',
      'extra':    '"some data"',
      'fid':      7
    }
  ]

def test_put_file_nosubs(pastclient):
  ts = int(time.time()) + 200
  db = psycopg2.connect(service='sdtp')
  response = pastclient.put('/sdtp/v1/files',
    headers = { 'Cert-UID': 'provider' },
    data = json.dumps({ 'files': [
      {
        'name':     'goodCallback2',
        'location': 'http://google.com',
        'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
        'size':     0,
        'expires':  ts,
        'tags': { 'Collection': '7', 'ESDT': 'MOD04' },
        'extra': 'some data',
        'callback': 'http://localhost/'
      },
      {
        'name':     'noCallback',
        'location': 'http://google.com',
        'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
        'size':     0,
        'expires':  ts,
        'tags': { 'Collection': '6', 'ESDT': 'MOD04' },
        'extra': 'some data',
        'callback': 'http://localhost/'
      }
    ]})
  )
  assert response.status_code == 204

  response = pastclient.delete('/sdtp/v1/files/8', headers = {'Cert-UID': 'admin'})
  assert response.status_code == 204

  time.sleep(7)
  with open('/builds/body.log', 'r+') as file:
    data = file.read()
    file.truncate(0)
  jsdata = json.loads(data.replace("\\x22", '"'))
  assert jsdata == {'expires': ts, 'fid': 8, 'name': 'goodCallback2', 'pending': []}
  with db:
    with db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as curs:
      curs.execute('SELECT * FROM FILE')
      files = curs.fetchall()
  assert [dict(row) for row in files] == [
    {
      'callback': 'http://foo/',
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  datetime.datetime(1970, 7, 2, 15, 20, 1),
      'extra':    '"some data"',
      'fid':      6,
      'location': 'http://google.com',
      'name':     'badCallback',
      'size':     0
    },
    {
      'name':     'badReturn',
      'location': 'http://google.com',
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'size':     0,
      'expires':  datetime.datetime(1970, 7, 2, 15, 20, 1),
      'callback': 'http://localhost/badReturn',
      'extra':    '"some data"',
      'fid':      7
    },
    {
      'name':     'noCallback',
      'location': 'http://google.com',
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'size':     0,
      'expires':  datetime.datetime.fromtimestamp(ts),
      'callback': 'http://localhost/',
      'extra':    '"some data"',
      'fid':      9
    }
  ]
