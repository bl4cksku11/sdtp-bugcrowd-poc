import pytest
import bin.startup
from flask import json

@pytest.mark.parametrize('header, uid, statusCode, expected', [
  (None,                         1, 401, None),
  ({ 'Cert-UID': 'fake' },       1, 403, None),
  ({ 'Cert-UID': 'subscriber' }, 1, 403, None),
  ({ 'Cert-UID': 'admin' },      1, 200, { '87462a7e-0474-4dfe-b31c-d0596670e0d3': { '': '' } }),
  ({ 'Cert-UID': 'provider' },   1, 200, { '87462a7e-0474-4dfe-b31c-d0596670e0d3': { '': '' } }),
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

@pytest.mark.parametrize('header, uid, tags, statusCode, expectedSubscriptions', [
  (None,                         1, None                                        , 401, {}),
  (None,                         1, { 'key': 'value', 'otherKey': 'otherValue' }, 401, {}),
  ({ 'Cert-UID': 'fake' },       1, None,                                         403, {}),
  ({ 'Cert-UID': 'fake' },       1, { 'key': 'value', 'otherKey': 'otherValue' }, 403, {}),
  ({ 'Cert-UID': 'subscriber' }, 1, None,                                         403, {}),
  ({ 'Cert-UID': 'subscriber' }, 1, { 'key': 'value', 'otherKey': 'otherValue' }, 403, {}),
  ({ 'Cert-UID': 'provider' },   1, None,                                         204, {}),
  ({ 'Cert-UID': 'provider' },   1, { 'key': 'value', 'otherKey': 'otherValue' }, 204, {}),
  ({ 'Cert-UID': 'admin' },      1, None,                                         204, {}),
  ({ 'Cert-UID': 'admin' },      1, { 'key': 'value', 'otherKey': 'otherValue' }, 204, {}),
])
def test_createSubscription(client, header, uid, tags, statusCode, expectedSubscriptions):
  response = client.put('/sdtp/v1/accounts/' + str(uid) + '/subscriptions', headers = header, query_string = tags)
  assert response.status_code == statusCode
  response = client.get('/sdtp/v1/accounts/' + str(uid) + '/subscriptions', headers = { 'Cert-UID': 'admin' })
  assert response.status_code == 200
  # TODO: Need a way to check if the stored subscriptions are correct
  # UUID makes this check a bit unpredictable
  #jsdata = json.loads(response.data)
  #assert jsdata == expectedSubscriptions
