import pytest
import bin.startup
from flask import json
import time

#
# Get list of pending accounts
#
@pytest.mark.parametrize('header, respCode, respBody',[
  (None,                         401, None),
  ({ 'Cert-UID': 'fake' },       403, None),
  ({ 'Cert-UID': 'subscriber' }, 403, None),
  ({ 'Cert-UID': 'admin' },      200, [{ 'uid': 1, 'username': 'user1', 'alias': None }, { 'uid': 2, 'username': 'user2', 'alias': None }, { 'uid': 3, 'username': 'user3', 'alias': None }]),
  ({ 'Cert-UID': 'provider' },   200, [{ 'uid': 1, 'username': 'user1', 'alias': None }, { 'uid': 2, 'username': 'user2', 'alias': None }, { 'uid': 3, 'username': 'user3', 'alias': None }])
])
def test_pending(client, header, respCode, respBody):
  response = client.get('/sdtp/v1/register', headers = header)
  assert response.status_code == respCode
  if respBody:
    jsdata = json.loads(response.data)
    assert jsdata == respBody

#
# Wait for pending accounts to time out and get list again
#
@pytest.mark.parametrize('sleepTime, header, respCode, respBody',[
  (7, None,                         401, None),
  (0, { 'Cert-UID': 'fake' },       403, None),
  (0, { 'Cert-UID': 'admin' },      200, [{ 'uid': 3, 'username': 'user3', 'alias': None }]),
  (0, { 'Cert-UID': 'provider' },   200, [{ 'uid': 3, 'username': 'user3', 'alias': None }]),
  (0, { 'Cert-UID': 'subscriber' }, 403, None)
])
def test_timedOutPending(client, sleepTime, header, respCode, respBody):
  time.sleep(sleepTime)
  response = client.get('/sdtp/v1/register', headers = header)
  assert response.status_code == respCode
  if respBody:
    jsdata = json.loads(response.data)
    assert jsdata == respBody

#
# Register a new pending account
#
@pytest.mark.parametrize('header, respCode, respBody',[
  (None,                    401, [{ 'uid': 3, 'username': 'user3', 'alias': None }]),
  ({ 'Cert-UID': 'user4' }, 204, [{ 'uid': 3, 'username': 'user3', 'alias': None}, { 'uid': 4, 'username': 'user4', 'alias': None }]),
  ({ 'Cert-UID': 'user4' }, 204, [{ 'uid': 3, 'username': 'user3', 'alias': None}, { 'uid': 4, 'username': 'user4', 'alias': None }]),
  ({ 'Cert-UID': 'user6' }, 204, [{ 'uid': 3, 'username': 'user3', 'alias': None}, { 'uid': 4, 'username': 'user4', 'alias': None }, { 'uid': 6, 'username': 'user6', 'alias': None }]),
  ({ 'Cert-UID': 'user7' }, 204, [{ 'uid': 3, 'username': 'user3', 'alias': None}, { 'uid': 4, 'username': 'user4', 'alias': None }, { 'uid': 6, 'username': 'user6', 'alias': None }, { 'uid': 7, 'username': 'user7', 'alias': None }]),
])
def test_createPending(client, header, respCode, respBody):
  response = client.put('/sdtp/v1/register', headers = header)
  assert response.status_code == respCode
  response = client.get('/sdtp/v1/register', headers = { 'Cert-UID': 'admin' })
  assert response.status_code == 200
  jsdata = json.loads(response.data)
  assert jsdata == respBody

#
# Delete pending account
#
@pytest.mark.parametrize('header, uid, respCode, respBody',[
  (None,                         6, 401, [{ 'uid': 3, 'username': 'user3', 'alias': None}, { 'uid': 4, 'username': 'user4', 'alias': None }, { 'uid': 6, 'username': 'user6', 'alias': None }, { 'uid': 7, 'username': 'user7', 'alias': None }]),
  ({ 'Cert-UID': 'fake' },       6, 403, [{ 'uid': 3, 'username': 'user3', 'alias': None}, { 'uid': 4, 'username': 'user4', 'alias': None }, { 'uid': 6, 'username': 'user6', 'alias': None }, { 'uid': 7, 'username': 'user7', 'alias': None }]),
  ({ 'Cert-UID': 'subscriber' }, 6, 403, [{ 'uid': 3, 'username': 'user3', 'alias': None}, { 'uid': 4, 'username': 'user4', 'alias': None }, { 'uid': 6, 'username': 'user6', 'alias': None }, { 'uid': 7, 'username': 'user7', 'alias': None }]),
  ({ 'Cert-UID': 'provider' },   6, 204, [{ 'uid': 3, 'username': 'user3', 'alias': None}, { 'uid': 4, 'username': 'user4', 'alias': None }, { 'uid': 7, 'username': 'user7', 'alias': None }]),
  ({ 'Cert-UID': 'admin' },      4, 204, [{ 'uid': 3, 'username': 'user3', 'alias': None}, { 'uid': 7, 'username': 'user7', 'alias': None }])
])
def test_deletePending(client, header, uid, respCode, respBody):
  response = client.delete('/sdtp/v1/register/' + str(uid), headers = header)
  assert response.status_code == respCode
  response = client.get('/sdtp/v1/register', headers = { 'Cert-UID': 'admin' })
  assert response.status_code == 200
  jsdata = json.loads(response.data)
  assert jsdata == respBody

#
# Move Pending account to registered
#
@pytest.mark.parametrize('header, uid, role, respCode, pending, registered', [
  (
    None, 3, 'subscriber', 401,
    [{ 'uid': 3, 'username': 'user3'}, { 'uid': 7, 'username': 'user7' }],
    [{ 'username': 'admin', 'uid': 1, 'role': 'admin', 'alias': None },{ 'username': 'provider', 'uid': 2, 'role': 'provider', 'alias': None },{ 'username': 'subscriber', 'uid': 3, 'role': 'subscriber', 'alias': None },{ 'username': 'metrics', 'uid': 4, 'role': 'metrics', 'alias': None }]
  ),
  (
    { 'Cert-UID': 'fake' }, 3, 'subscriber', 403,
    [{ 'uid': 3, 'username': 'user3'}, { 'uid': 7, 'username': 'user7' }],
    [{ 'username': 'admin', 'uid': 1, 'role': 'admin', 'alias': None },{ 'username': 'provider', 'uid': 2, 'role': 'provider', 'alias': None },{ 'username': 'subscriber', 'uid': 3, 'role': 'subscriber', 'alias': None },{ 'username': 'metrics', 'uid': 4, 'role': 'metrics', 'alias': None }]
  ),
  (
    { 'Cert-UID': 'subscriber' }, 3, 'subscriber', 403,
    [{ 'uid': 3, 'username': 'user3'}, { 'uid': 7, 'username': 'user7' }],
    [{ 'username': 'admin', 'uid': 1, 'role': 'admin', 'alias': None },{ 'username': 'provider', 'uid': 2, 'role': 'provider', 'alias': None },{ 'username': 'subscriber', 'uid': 3, 'role': 'subscriber', 'alias': None },{ 'username': 'metrics', 'uid': 4, 'role': 'metrics', 'alias': None }]
  ),
  (
    { 'Cert-UID': 'provider' },   3, 'provider',   403,
    [{ 'uid': 3, 'username': 'user3'}, { 'uid': 7, 'username': 'user7' }],
    [{ 'username': 'admin', 'uid': 1, 'role': 'admin', 'alias': None },{ 'username': 'provider', 'uid': 2, 'role': 'provider', 'alias': None },{ 'username': 'subscriber', 'uid': 3, 'role': 'subscriber', 'alias': None },{ 'username': 'metrics', 'uid': 4, 'role': 'metrics', 'alias': None }]
  ),
  (
    { 'Cert-UID': 'provider' },   3, 'admin',      403,
    [{ 'uid': 3, 'username': 'user3'}, { 'uid': 7, 'username': 'user7' }],
    [{ 'username': 'admin', 'uid': 1, 'role': 'admin', 'alias': None },{ 'username': 'provider', 'uid': 2, 'role': 'provider', 'alias': None },{ 'username': 'subscriber', 'uid': 3, 'role': 'subscriber', 'alias': None },{ 'username': 'metrics', 'uid': 4, 'role': 'metrics', 'alias': None }]
  ),
  (
    { 'Cert-UID': 'provider' },   3, 'foo',        400,
    [{ 'uid': 3, 'username': 'user3'}, { 'uid': 7, 'username': 'user7' }],
    [{ 'username': 'admin', 'uid': 1, 'role': 'admin', 'alias': None },{ 'username': 'provider', 'uid': 2, 'role': 'provider', 'alias': None },{ 'username': 'subscriber', 'uid': 3, 'role': 'subscriber', 'alias': None },{ 'username': 'metrics', 'uid': 4, 'role': 'metrics', 'alias': None }]
  ),
  (
    { 'Cert-UID': 'provider' },   3, 'subscriber',        204,
    [{ 'uid': 7, 'username': 'user7' }],
    [
      { 'username': 'admin', 'uid': 1, 'role': 'admin', 'alias': None },
      { 'username': 'provider', 'uid': 2, 'role': 'provider', 'alias': None },
      { 'username': 'subscriber', 'uid': 3, 'role': 'subscriber', 'alias': None },
      { 'username': 'metrics', 'uid': 4, 'role': 'metrics', 'alias': None },
      { 'username': 'user3', 'uid': 5, 'role': 'subscriber', 'alias': None }
    ]
  ),
  (
    { 'Cert-UID': 'admin' },   7, 'admin',        204,
    [],
    [
      { 'username': 'admin', 'uid': 1, 'role': 'admin', 'alias': None },
      { 'username': 'provider', 'uid': 2, 'role': 'provider', 'alias': None },
      { 'username': 'subscriber', 'uid': 3, 'role': 'subscriber', 'alias': None },
      { 'username': 'metrics', 'uid': 4, 'role': 'metrics', 'alias': None },
      { 'username': 'user3', 'uid': 5, 'role': 'subscriber', 'alias': None },
      { 'username': 'user7', 'uid': 6, 'role': 'admin', 'alias': None }
    ]
  )
])
def test_movePending(client, header, uid, role, respCode, pending, registered):
  response = client.patch('/sdtp/v1/register/' + str(uid), headers = header, query_string = {'role': role})
  assert response.status_code == respCode
  response = client.get('/sdtp/v1/register', headers = { 'Cert-UID': 'admin' })
  assert response.status_code == 200
  jsdata = json.loads(response.data)
  assert jsdata == pending
  response = client.get('/sdtp/v1/accounts', headers = { 'Cert-UID': 'admin' })
  assert response.status_code == 200
  jsdata = json.loads(response.data)
  assert jsdata == registered

def test_firstRegistration(client):
  # Delete all accounts
  assert client.delete('/sdtp/v1/accounts/6', headers = { 'Cert-UID': 'admin' }).status_code == 204
  assert client.delete('/sdtp/v1/accounts/5', headers = { 'Cert-UID': 'admin' }).status_code == 204
  assert client.delete('/sdtp/v1/accounts/4', headers = { 'Cert-UID': 'admin' }).status_code == 204
  assert client.delete('/sdtp/v1/accounts/3', headers = { 'Cert-UID': 'admin' }).status_code == 204
  assert client.delete('/sdtp/v1/accounts/2', headers = { 'Cert-UID': 'admin' }).status_code == 204
  assert client.delete('/sdtp/v1/accounts/1', headers = { 'Cert-UID': 'admin' }).status_code == 204
  assert client.get('/sdtp/v1/accounts', headers = { 'Cert-UID': 'admin' }).status_code == 403
  assert client.put('/sdtp/v1/register', headers = { 'Cert-UID': 'admin' }).status_code == 204
  response = client.get('/sdtp/v1/accounts', headers = { 'Cert-UID': 'admin' })
  assert response.status_code == 200
  jsdata = json.loads(response.data)
  assert jsdata == [{ 'username': 'admin', 'role': 'admin', 'uid': 7, 'alias': None }]
