import logging

from flask         import has_request_context
from flask         import request
from flask         import g
from flask.logging import default_handler

class RequestFormatter(logging.Formatter):
  def format(self, record):
    record.requestID = 'Background'
    if has_request_context():
      record.requestID = g.requestID 
    return super().format(record)

default_handler.setFormatter(RequestFormatter('[%(asctime)s] [%(levelname)s] [%(requestID)s] %(message)s'))
