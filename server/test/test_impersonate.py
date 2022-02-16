import pytest
import time
import bin.startup
from flask import json

@pytest.mark.parametrize('header, queryParams, respCode, respBody', [
  ({'Cert-UID': 'admin'}, {'maxfile': 1}, 200, { 'files': [
    { 
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '1970-07-02',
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
  ({'Cert-UID': 'admin', 'SDTP-Impersonate-User': 'provider'}, {'maxfile': 1}, 200, { 'files': [
    {
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '1970-07-02',
      'fileid':   2,
      'name':     'file2',
      'size':     0,
      'tags': {
        'Collection': '6',
        'ESDT':       'MOD04'
      }
    }
  ]}),
  ({'Cert-UID': 'provider', 'SDTP-Impersonate-User': 'admin'}, {'maxfile': 1}, 200, { 'files': [
    { 
      'checksum': 'md5:d41d8cd98f00b204e9800998ecf8427e',
      'expires':  '1970-07-02',
      'fileid':   1,
      'name':     'file1',
      'size':     0,
      'tags': {
        'Collection': '5',
        'ESDT':       'MOD04',
        'Type':       'Browse'
      }
    }
  ]})
])
def test_listFiles(client, header, queryParams, respCode, respBody):
  response = client.get('/sdtp/v1/files', headers = header, query_string = queryParams)
  assert response.status_code == respCode
  if respBody:
    jsdata = json.loads(response.data)
    assert jsdata == respBody
