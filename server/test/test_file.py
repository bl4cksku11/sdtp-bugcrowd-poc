import pytest
import time
import io
import gzip
import bin.startup
from flask import json
import psycopg2

@pytest.mark.parametrize('header, queryParams, respCode, respBody', [
  (None,                  None,      401, None),
  ({'Cert-UID': 'fake'},  None,      403, None),
  ({'Cert-UID': 'admin'}, None,      200, { 'files': [
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   1,
      'name':     'file1',
      'size':     0,
      'tags': {
        'Collection': '5',
        'ESDT':       'MOD04',
        'Type':       'Browse'
      }
    },
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   2,
      'name':     'file2',
      'size':     0,
      'tags': {
        'Collection': '6',
        'ESDT':       'MOD04'
      }
    }
  ]}),
  ({'Cert-UID': 'provider'}, None,  200, { 'files': [
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   2,
      'name':     'file2',
      'size':     0,
      'tags': {
        'Collection': '6',
        'ESDT':       'MOD04'
      }
    }
  ]}),
  ({'Cert-UID': 'subscriber'}, None, 200, { 'files': [
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   1,
      'name':     'file1',
      'size':     0,
      'tags': {
        'Collection': '5',
        'ESDT':       'MOD04',
        'Type':       'Browse'
      }
    },
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   2,
      'name':     'file2',
      'size':     0,
      'tags': {
        'Collection': '6',
        'ESDT':       'MOD04'
      }
    },
    # NOTE added to fix this unit test when rewriting the /files query.
    # Technically the following 2 files SHOULD NOT be in the subfiles table as
    # neither has any tags. Simply removing those files from subfiles caused a
    # cascade of unit test failures and fixing all tests is outside the scope
    # of this merge request.
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   3,
      'name':     'file3',
      'size':     0,
      'tags': {}
    },
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   4,
      'name':     'file4',
      'size':     0,
      'tags': {}
    }
  ]}),
  ({'Cert-UID': 'provider'}, {'Collection': '6'}, 200, { 'files': [
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   2,
      'name':     'file2',
      'size':     0,
      'tags': {
        'Collection': '6',
        'ESDT':       'MOD04'
      }
    }
  ]}),
  ({'Cert-UID': 'provider'}, {'ESDT': 'MOD04'}, 200, { 'files': [
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   2,
      'name':     'file2',
      'size':     0,
      'tags': {
        'Collection': '6',
        'ESDT':       'MOD04'
      }
    }
  ]}),
  ({'Cert-UID': 'provider'}, {'Collection': '6', 'ESDT': 'MOD04'}, 200, { 'files': [
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   2,
      'name':     'file2',
      'size':     0,
      'tags': {
        'Collection': '6',
        'ESDT':       'MOD04'
      }
    }
  ]}),
  ({'Cert-UID': 'provider'}, {'Collection': '5'}, 200, { 'files': [] }),
  ({'Cert-UID': 'provider'}, {'Collection': '5', 'ESDT': 'MOD04'}, 200, { 'files': [] }),
  ({'Cert-UID': 'admin'}, {'maxfile': 'foo'}, 400, None),
  ({'Cert-UID': 'admin'}, {'startfileid': 'foo'}, 400, None),
  ({'Cert-UID': 'admin'}, {'maxfile': 1},      200, { 'files': [
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   1,
      'name':     'file1',
      'size':     0,
      'tags': {
        'Collection': '5',
        'ESDT':       'MOD04',
        'Type':       'Browse'
      }
    }
  ]}),
  ({'Cert-UID': 'admin'}, {'maxfile': 10},      200, { 'files': [
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   1,
      'name':     'file1',
      'size':     0,
      'tags': {
        'Collection': '5',
        'ESDT':       'MOD04',
        'Type':       'Browse'
      }
    },
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   2,
      'name':     'file2',
      'size':     0,
      'tags': {
        'Collection': '6',
        'ESDT':       'MOD04'
      }
    }
  ]}),
  ({'Cert-UID': 'admin'}, {'startfileid': 1},      200, { 'files': [
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   2,
      'name':     'file2',
      'size':     0,
      'tags': {
        'Collection': '6',
        'ESDT':       'MOD04'
      }
    }
  ]}),
])
def test_listFiles(client, header, queryParams, respCode, respBody):
  response = client.get('/sdtp/v1/files', headers = header, query_string = queryParams)
  assert response.status_code == respCode
  if respBody:
    jsdata = json.loads(response.data)
    assert jsdata == respBody

@pytest.mark.parametrize('header, fileID, respCode, respHeader, contents', [
  ( None,                       1, 401, None,               None),
  ( {'Cert-UID': 'fake'},       1, 403, None,               None),
  ( {'Cert-UID': 'admin'},      1, 200, 'X-Accel-Redirect', '/file1/location'),
  ( {'Cert-UID': 'provider'},   2, 200, 'X-Sendfile',       '/file2/location'),
  ( {'Cert-UID': 'subscriber'}, 4, 302, 'Location',         'http://www.google.com'),
  ( {'Cert-UID': 'subscriber'}, 3, 200, None,               None),
  ( {'Cert-UID': 'provider'},   1, 404, None,               None),
])
def test_file_access(client, header, fileID, respCode, respHeader, contents) :
  response = client.get('/sdtp/v1/files/' + str(fileID), headers = header)
  assert response.status_code == respCode
  if respHeader:
    assert response.headers[respHeader] == contents

@pytest.mark.parametrize('header, fileRange, respCode, respBody', [
  ( None,                 '1',       401, None),
  ( None,                 '1-10',    401, None),
  ( None,                 'foo',     404, None),
  ( None,                 '1-bar',   404, None),
  ( None,                 'foo-bar', 404, None),
  ( {'Cert-UID': 'fake'}, '1',       403, None),
  ( {'Cert-UID': 'fake'}, '1-10',    403, None),
  ( {'Cert-UID': 'fake'}, 'foo',     404, None),
  ( {'Cert-UID': 'fake'}, '1-bar',   404, None),
  ( {'Cert-UID': 'fake'}, 'foo-bar', 404, None),
  ( {'Cert-UID': 'subscriber'}, '1', 204, { 'files': [
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   1,
      'name':     'file1',
      'size':     0,
      'tags': {
        'Collection': '5',
        'ESDT':       'MOD04',
        'Type':       'Browse'
      }
    },
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   2,
      'name':     'file2',
      'size':     0,
      'tags': {
        'Collection': '6',
        'ESDT':       'MOD04'
      }
    }
  ]}),
  ( {'Cert-UID': 'provider'}, '1', 204, { 'files': [
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   1,
      'name':     'file1',
      'size':     0,
      'tags': {
        'Collection': '5',
        'ESDT':       'MOD04',
        'Type':       'Browse'
      }
    },
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'fileid':   2,
      'name':     'file2',
      'size':     0,
      'tags': {
        'Collection': '6',
        'ESDT':       'MOD04'
      }
    }
  ]}),
  ( {'Cert-UID': 'admin'}, '0-3', 204, [] ),
])
def test_file_delete(client, header, fileRange, respCode, respBody):
  response = client.delete('/sdtp/v1/files/' + fileRange, headers = header)
  assert response.status_code == respCode
  if respBody:
    response = client.get('/sdtp/v1/files', headers = { 'Cert-UID': 'admin' })
    assert response.status_code == 200
    jsdata = json.loads(response.data)
    assert jsdata == respBody

@pytest.mark.parametrize('header, reqData, gz, respCode, respBody', [
  ( None,                         None,                                             False, 401, None ),
  ( { 'Cert-UID': 'fake'       }, None,                                             False, 403, None ),
  ( { 'Cert-UID': 'subscriber' }, None,                                             False, 403, None ),
  ( { 'Cert-UID': 'provider'   }, None,                                             False, 400, None ),
  ( { 'Cert-UID': 'admin'      }, None,                                             False, 400, None ),
  ( { 'Cert-UID': 'admin'      }, json.dumps({ 'random': 'field' }),                False, 400, None ),
  ( { 'Cert-UID': 'admin'      }, json.dumps([ { 'random': 'field' } ]),            False, 400, None ),
  ( { 'Cert-UID': 'admin'      }, 'random string',                                  False, 400, None ),
  ( { 'Cert-UID': 'admin'      }, json.dumps({ 'files' : { 'random': 'string' } }), False, 400, None ),
  ( { 'Cert-UID': 'provider'   }, json.dumps({ 'files' : [
    {
      'name':     'file5',
      'location': 'http://google.com',
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'size':     0,
      'expires':  4086688800,
      'tags': { 'Collection': '6', 'ESDT': 'MOD04' },
      'extra': 'some data'
    },
    {
      'name': 'file6',
      'location': 'http://yahoo.com',
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'size':      0,
      'expires':   '2099-07-02 15:20:01',
      'tags': { 'Collection': '7', 'ESDT': 'MOD04' },
      'extra': { 'some': 'data' }
    },
    {
      'name': 'file7',
      'location': 'http://bing.com',
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'size':      0,
      'tags': { 'Collection': '6', 'ESDT': 'MOD03' }
    }
  ]}), False, 204, { 'files': [
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'extra':    'some data',
      'fileid':   5,
      'name':     'file5',
      'size':     0,
      'tags':     {
        'Collection': '6',
        'ESDT':       'MOD04'
      }
    },
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'extra':    { 'some': 'data' },
      'fileid':   6,
      'name':     'file6',
      'size':     0,
      'tags':     {
        'Collection': '7',
        'ESDT':       'MOD04'
      }
    }
  ]}),
  ( { 'Cert-UID': 'provider'   }, json.dumps({ 'files' : [
    {
      'name':     'file8',
      'location': 'http://google.com',
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'size':     0,
      'expires':  4086688801,
      'tags': { 'Collection': '6', 'ESDT': 'MOD04' },
      'extra': 'some data'
    },
    {
      'name': 'file9',
      'location': 'http://yahoo.com',
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'size':      0,
      'expires':   '2099-07-02 15:20:01',
      'tags': { 'Collection': '7', 'ESDT': 'MOD04' },
      'extra': { 'some': 'data' }
    },
    {
      'name': 'file10',
      'location': 'http://bing.com',
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'size':      0,
      'tags': { 'Collection': '6', 'ESDT': 'MOD03' }
    }
  ]}), True, 204, { 'files': [
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'extra':    'some data',
      'fileid':   5,
      'name':     'file5',
      'size':     0,
      'tags':     {
        'Collection': '6',
        'ESDT':       'MOD04'
      }
    },
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'extra':    { 'some': 'data' },
      'fileid':   6,
      'name':     'file6',
      'size':     0,
      'tags':     {
        'Collection': '7',
        'ESDT':       'MOD04'
      }
    },
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'extra':    'some data',
      'fileid':   8,
      'name':     'file8',
      'size':     0,
      'tags':     {
        'Collection': '6',
        'ESDT':       'MOD04'
      }
    },
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'extra':    { 'some': 'data' },
      'fileid':   9,
      'name':     'file9',
      'size':     0,
      'tags':     {
        'Collection': '7',
        'ESDT':       'MOD04'
      }
    }
  ]})
])
def test_put_file(client, header, gz, reqData, respCode, respBody):
  if gz:
    buf = io.BytesIO()
    fp = gzip.GzipFile(mode='wb', fileobj=buf)
    fp.write(reqData.encode('utf-8'))
    fp.close()
    reqData = buf.getvalue()

    header['Content-Encoding'] = 'gzip'

  response = client.put('/sdtp/v1/files', headers = header, data = reqData )
  assert response.status_code == respCode
  if respBody:
    response = client.get('/sdtp/v1/files', headers = { 'Cert-UID': 'admin' })
    assert response.status_code == 200
    jsdata = json.loads(response.data)
    assert jsdata == respBody

def test_put_file_no_expires(client):
  ts1 = int(time.time()) + 15638400 #the expected timestamp when using the global level expiration
  ts2 = int(time.time()) + 3600 #the expected timestamp when using the account level expiration
  response = client.put('/sdtp/v1/files', headers = { 'Cert-UID': 'provider'   },
                        data = json.dumps({ 'files' : [
                        {
                          'name':     'file11',
                          'location': 'http://google.com',
                          'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
                          'size':     0,
                          'tags': {
                            'Collection': '5',
                            'ESDT': 'MOD04'
                          },
                          'extra': 'some data'
                        },
                      ]})
                      )
  assert response.status_code == 204

  # Verify that the global configuration value was used when setting expires when adding the
  # file to the admin queue and the account level expiration was used when adding the file to
  # to the subscriber queue. The /sdtp/v1/files endpoint returns the date only so we need to
  # query the database to validate that the expires timestamp is within an expected time range
  connection = psycopg2.connect('service=sdtp')
  with connection.cursor() as curs:
    with connection:
      with connection.cursor() as curs:
        curs.execute('SELECT EXTRACT(EPOCH FROM expires)::INTEGER FROM subfiles WHERE uid = 1 AND fid = 11')
        assert curs.rowcount == 1
        row = curs.fetchone()
        assert abs(ts1 - row[0]) < 100
        curs.execute('SELECT EXTRACT(EPOCH FROM expires)::INTEGER FROM subfiles WHERE uid = 3 AND fid = 11')
        assert curs.rowcount == 1
        row = curs.fetchone()
        assert abs(ts2 - row[0]) < 100


def test_put_file_gz_too_large(client):
    buf = io.BytesIO()
    fp = gzip.GzipFile(mode='wb', fileobj=buf)
    # The configuration file sets the max length to 10MiB. 11,000,000 bytes of
    # uncompressed data is beyond that size.
    fp.write(bytearray(10 ** 7 + 10 ** 6))
    fp.close()
    data = buf.getvalue()
    headers = { 'Content-Encoding': 'gzip', 'Cert-UID': 'admin' }

    response = client.put('/sdtp/v1/files', headers=headers, data=data)
    assert response.status_code == 413

def test_put_file_too_large(client):
    data = bytes(10 ** 7 + 10 ** 6)
    headers = { 'Cert-UID': 'admin' }
    response = client.put('/sdtp/v1/files', headers=headers, data=data)
    assert response.status_code == 413

def test_put_file_unk_encoding(client):
    data = bytes(100)
    headers = { 'Cert-UID': 'admin', 'Content-Encoding': 'unknownEncoding' }
    response = client.put('/sdtp/v1/files', headers=headers, data=data)
    assert response.status_code == 415
