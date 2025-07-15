import pytest
import bin.startup
from flask import json

@pytest.mark.parametrize('header, uid, statusCode, expected', [
  (None,                         1, 401, None),
  ({ 'Cert-UID': 'fake' },       1, 403, None),
  ({ 'Cert-UID': 'subscriber' }, 1, 403, None),
  ({ 'Cert-UID': 'admin' },      1, 200, { '87462a7e-0474-4dfe-b31c-d0596670e0d3': { 'ESDT': 'MOD04' } }),
  ({ 'Cert-UID': 'provider' },   1, 200, { '87462a7e-0474-4dfe-b31c-d0596670e0d3': { 'ESDT': 'MOD04' } }),
  ({ 'Cert-UID': 'admin' },      2, 200, { 'f561d3bd-b48b-4b24-bb1c-7eea0218dc67': { 'Collection': '6' }}),
  ({ 'Cert-UID': 'admin' },      3, 200, { '5123301a-9d02-4daa-bb4a-2f678c3053ff': { 'Collection': '5', 'ESDT': 'MOD04' }})
])
def test_listSubscriptions(client, header, uid, statusCode, expected):
  response = client.get('/sdtp/v1/accounts/' + str(uid) + '/subscriptions', headers = header)
  assert response.status_code == statusCode
  if expected:
    jsdata = json.loads(response.data)
    assert jsdata == expected

@pytest.mark.parametrize('header, uid, sid, statusCode', [
  (None,                         1, '87462a7e-0474-4dfe-b31c-d0596670e0d3', 401),
  ({ 'Cert-UID': 'fake' },       1, '87462a7e-0474-4dfe-b31c-d0596670e0d3', 403),
  ({ 'Cert-UID': 'subscriber' }, 1, '87462a7e-0474-4dfe-b31c-d0596670e0d3', 403),
  ({ 'Cert-UID': 'admin' },      2, '87462a7e-0474-4dfe-b31c-d0596670e0d3', 204),
  ({ 'Cert-UID': 'provider' },   1, '87462a7e-0474-4dfe-b31c-d0596670e0d3', 204),
  ({ 'Cert-UID': 'admin' },      2, 'f561d3bd-b48b-4b24-bb1c-7eea0218dc67', 204)
])
def test_deleteSubscription(client, header, uid, sid, statusCode):
  response = client.delete('/sdtp/v1/accounts/' + str(uid) + '/subscriptions/' + sid, headers = header)
  assert response.status_code == statusCode

@pytest.mark.parametrize('header, uid, tags, statusCode, getCode, expectedSubscriptions', [
  (None,                         1, None                                        , 401, 401, {}),
  (None,                         1, { 'key': 'value', 'otherKey': 'otherValue' }, 401, 401, {}),
  ({ 'Cert-UID': 'fake' },       1, None,                                         403, 403, {}),
  ({ 'Cert-UID': 'fake' },       1, { 'key': 'value', 'otherKey': 'otherValue' }, 403, 403, {}),
  ({ 'Cert-UID': 'subscriber' }, 1, None,                                         403, 403, {}),
  ({ 'Cert-UID': 'subscriber' }, 1, { 'key': 'value', 'otherKey': 'otherValue' }, 403, 403, {}),
  ({ 'Cert-UID': 'provider' },   1, None,                                         400, 200, {}),
  ({ 'Cert-UID': 'provider' },   1, { 'key': 'value', 'otherKey': 'otherValue' }, 204, 200, { 'uuid': { 'key': 'value', 'otherKey': 'otherValue' }}),
  ({ 'Cert-UID': 'admin' },      1, None,                                         400, 200, { 'uuid': { 'key': 'value', 'otherKey': 'otherValue' }}),
  ({ 'Cert-UID': 'admin' },      1, { 'key': 'value', 'otherKey': 'otherValue' }, 204, 200, { 'uuid': { 'key': 'value', 'otherKey': 'otherValue' }, 'uuid2': { 'key': 'value', 'otherKey': 'otherValue' }}),
])
def test_createSubscription(client, header, uid, tags, statusCode, getCode, expectedSubscriptions):
  response = client.put('/sdtp/v1/accounts/' + str(uid) + '/subscriptions', headers = header, query_string = tags)
  assert response.status_code == statusCode
  response = client.get('/sdtp/v1/accounts/' + str(uid) + '/subscriptions', headers = header)
  assert response.status_code == getCode
  if getCode == 200:
    jsdata = json.loads(response.data)
    assert list(jsdata.values()) == list(expectedSubscriptions.values())

# Make sure adding tags as file upload mechanism returns error
def test_fileUploadSubscription(client):
  response = client.put('/sdtp/v1/accounts/1/subscriptions', headers = { 'Cert-UID': 'provider' }, data = { 'key': 'value' } )
  assert response.status_code == 400

# Above test adds two identical subscriptions for user admin
# Check here to make sure file is added to user account only once and no duplicate key errors
def test_fileAdd(client):
  response = client.put('/sdtp/v1/files',
                        headers = { 'Cert-UID': 'provider' },
                        data = json.dumps({ 'files' : [
                          {
                            'name':     'fileTwice',
                            'location': 'http://google.com',
                            'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
                            'size':     0,
                            'expires':  4086688801,
                            'tags': { 'key': 'value', 'otherKey': 'otherValue' },
                            'extra': 'some data'
                          }
                        ]}))
  assert response.status_code == 204
  response = client.get('/sdtp/v1/files', headers = { 'Cert-UID': 'admin'})
  assert response.status_code == 200
  jsdata = json.loads(response.data)
  assert jsdata == { 'files': [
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
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '2099-07-02',
      'extra':    'some data',
      'fileid':   5,
      'name':     'fileTwice',
      'size':     0,
      'tags':     {
        'key':      'value',
        'otherKey': 'otherValue'
      },
      'extra': 'some data'
    }
  ]}
