import pytest
import bin.startup
from flask import json

import psycopg2

def test_base(client):
  # Make sure conections works
  response = client.get('/sdtp/v1/', headers= { 'Cert-UID': 'admin' })
  assert response.status_code == 200
  jsdata = json.loads(response.data)
  assert jsdata == { 'server': 'running', 'version': 'UNSET', 'db': 'running', 'user': 'admin', 'role': 'admin' }
  
  # Terminate all existing connections
  db = psycopg2.connect(service='sdtp')
  with db as conn:
    with conn.cursor() as curs:
      curs.execute('SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE pid <> pg_backend_pid()')

  # Retry to see if connection is established again
  response = client.get('/sdtp/v1/', headers= { 'Cert-UID': 'admin' })
  assert response.status_code == 200
  jsdata = json.loads(response.data)
  assert jsdata == { 'server': 'running', 'version': 'UNSET', 'db': 'running', 'user': 'admin', 'role': 'admin' }
