import pytest
import bin.startup
from flask import json

def test_requestID(client):
  response = client.get('/sdtp/v1/')
  assert response.status_code == 401
  assert response.headers.get('SDTP-TransactionID') != None

def test_providedRequestID(client):
  response = client.get('/sdtp/v1/', headers = { 'Request-ID': 'abcd' })
  assert response.status_code == 401
  assert response.headers.get('SDTP-TransactionID') == 'abcd'
