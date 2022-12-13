import pytest
import bin.startup
from flask import json

@pytest.mark.parametrize('username, statusCode, expected', [
  (None,         401, None),
  ('fake',       403, None),
  ('admin',      200, { 'server': 'running', 'version': 'UNSET', 'db': 'running', 'user': 'admin',      'role': 'admin' }),
  ('provider',   200, { 'server': 'running', 'version': 'UNSET', 'db': 'running', 'user': 'provider',   'role': 'provider' }),
  ('subscriber', 200, { 'server': 'running', 'version': 'UNSET', 'db': 'running', 'user': 'subscriber', 'role': 'subscriber' })
])
def test_base(client, username, statusCode, expected):
  if username:
    response = client.get('/sdtp/v1/', headers= { 'Cert-UID': username })
  else:
    response = client.get('/sdtp/v1/')
  assert response.status_code == statusCode
  if expected:
    jsdata = json.loads(response.data)
    assert jsdata == expected
