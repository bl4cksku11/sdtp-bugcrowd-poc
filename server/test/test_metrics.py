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
    """# HELP sdtp_all_files Number of files still tracked by SDTP
# TYPE sdtp_all_files gauge
sdtp_all_files 4.0
# HELP sdtp_stale_files Number of files no longer in any subscriber queue
# TYPE sdtp_stale_files gauge
sdtp_stale_files 0.0
# HELP sdtp_pending_files Number of files pending to be acknowledged for user
# TYPE sdtp_pending_files gauge
sdtp_pending_files{alias="None",username="metrics"} 0.0
sdtp_pending_files{alias="None",username="provider"} 1.0
sdtp_pending_files{alias="None",username="subscriber"} 4.0
sdtp_pending_files{alias="None",username="admin"} 2.0
"""
  ),
  (
    {'Cert-UID': 'metrics'},
    200,
    """# HELP sdtp_all_files Number of files still tracked by SDTP
# TYPE sdtp_all_files gauge
sdtp_all_files 4.0
# HELP sdtp_stale_files Number of files no longer in any subscriber queue
# TYPE sdtp_stale_files gauge
sdtp_stale_files 0.0
# HELP sdtp_pending_files Number of files pending to be acknowledged for user
# TYPE sdtp_pending_files gauge
sdtp_pending_files{alias="None",username="metrics"} 0.0
sdtp_pending_files{alias="None",username="provider"} 1.0
sdtp_pending_files{alias="None",username="subscriber"} 4.0
sdtp_pending_files{alias="None",username="admin"} 2.0
"""
 )
])
def test_listFiles(client, header, respCode, respBody):
  response = client.get('/sdtp/v1/metrics', headers = header)
  assert response.status_code == respCode
  if respBody:
    assert response.data.decode() == respBody

def test_noMetrics(noPromClient):
  response = noPromClient.get('/sdtp/v1/metrics', headers = {'Cert-UID': 'admin'})
  assert response.status_code == 404