import pytest
import bin.startup
from flask import json
import psycopg2

def test_schema(client):
  connection = psycopg2.connect('service=sdtp')
  with connection:
    with connection.cursor() as curs:
      curs.execute('SELECT * FROM account')
      assert curs.rowcount == 3
