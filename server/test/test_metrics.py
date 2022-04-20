import pytest
import time
import bin.startup
from flask import json

@pytest.mark.parametrize('header, respCode, respBody', [
  (None,                        401, None),
  ({'Cert-UID': 'fake'},        403, None),
  ({'Cert-UID': 'subscriber'},  403, None),
  (
    {'Cert-UID': 'admin'},
    200,
    """# HELP all_files Number of files still tracked by SDTP
# TYPE all_files gauge
all_files 4.0
# HELP stale_files Number of files no longer in any subscriber queue
# TYPE stale_files gauge
stale_files 0.0
# HELP pending_files Number of files pending to be acknowledged for user
# TYPE pending_files gauge
pending_files{username="admin"} 2.0
pending_files{username="provider"} 1.0
pending_files{username="subscriber"} 4.0
"""
  ),
  (
    {'Cert-UID': 'metrics'},
    200,
    """# HELP all_files Number of files still tracked by SDTP
# TYPE all_files gauge
all_files 4.0
# HELP stale_files Number of files no longer in any subscriber queue
# TYPE stale_files gauge
stale_files 0.0
# HELP pending_files Number of files pending to be acknowledged for user
# TYPE pending_files gauge
pending_files{username="admin"} 2.0
pending_files{username="provider"} 1.0
pending_files{username="subscriber"} 4.0
"""
 )
])
def test_listFiles(client, header, respCode, respBody):
  response = client.get('/sdtp/v1/metrics', headers = header)
  assert response.status_code == respCode
  if respBody:
    assert response.data.decode() == respBody
