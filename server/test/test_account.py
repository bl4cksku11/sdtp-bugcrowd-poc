import pytest
import bin.startup
from flask import json

EXPECTED_USER_LIST = [
  {'username': 'admin',       'uid': 1, 'role': 'admin',      'alias': None, 'expiration': None},
  {'username': 'provider',    'uid': 2, 'role': 'provider',   'alias': None, 'expiration': 3600},
  {'username': 'subscriber',  'uid': 3, 'role': 'subscriber', 'alias': None, 'expiration': 3600},
  {'username': 'metrics',     'uid': 4, 'role': 'metrics',    'alias': None, 'expiration': 3600},
]

@pytest.mark.parametrize('header, respCode, expected', [
  (None,                       401, None),
  ({'Cert-UID': 'fake'},       403, None),
  ({'Cert-UID': 'subscriber'}, 403, None),
  ({'Cert-UID': 'provider'},   200, EXPECTED_USER_LIST),
  ({'Cert-UID': 'admin'},      200, EXPECTED_USER_LIST),
])
def test_listAccounts(client, header, respCode, expected):
  response = client.get('/sdtp/v1/accounts', headers = header)
  assert response.status_code == respCode
  if expected == None:
    assert response.data == b''
  else:
    jsdata = json.loads(response.data)
    assert jsdata == expected

@pytest.mark.parametrize('header, uid, respCode, expected', [
  (None,                        3, 401, EXPECTED_USER_LIST),
  ({'Cert-UID': 'fake'},        3, 403, EXPECTED_USER_LIST),
  ({'Cert-UID': 'subscriber'},  3, 403, EXPECTED_USER_LIST),
  ({'Cert-UID': 'provider'},    1, 403, EXPECTED_USER_LIST),
  ({'Cert-UID': 'provider'},    2, 403, EXPECTED_USER_LIST),
  ({'Cert-UID': 'provider' },   3, 204, [
    {'username': 'admin',     'uid': 1, 'role': 'admin',    'alias': None, 'expiration': None},
    {'username': 'provider',  'uid': 2, 'role': 'provider', 'alias': None, 'expiration': 3600},
    {'username': 'metrics',   'uid': 4, 'role': 'metrics',  'alias': None, 'expiration': 3600},
  ]),
  ({'Cert-UID': 'admin' },      2, 204, [
    {'username': 'admin',     'uid': 1, 'role': 'admin', 'alias': None, 'expiration': None},
    {'username': 'metrics',   'uid': 4, 'role': 'metrics', 'alias': None, 'expiration': 3600},
  ]),
])
def test_deleteAccounts(client, header, uid, respCode, expected):
  response = client.delete('/sdtp/v1/accounts/' + str(uid), headers = header)
  assert response.status_code == respCode
  response = client.get('/sdtp/v1/accounts', headers = { 'Cert-UID': 'admin' })
  assert response.status_code == 200
  jsdata = json.loads(response.data)
  assert jsdata == expected
