import argparse
import urllib
import http.client
import ssl
import logging
import json

class Config:
  def __init__(self, parser, log, settings):
    self.settings = settings
    self.parser   = parser
    self.log      = log
    self.parser.set_defaults(func=self.__process)
    self.parser.add_argument("--max-files",                         default=None,                       help="Set the maximum number of files the server returns in a single file listing")
    self.parser.add_argument("--cleanup",    type=self.__convertToSeconds, default=None,                       help="Sets the interval between cleanup processes.")
    self.parser.add_argument("--expiration", type=self.__convertToSeconds, default=None,                       help="Sets the maximum time files are kept in system.")
    self.parser.add_argument("--use-sqlite",                        default=False, action='store_true', help="Sets the active database type to SQLite. This should only be needed during initial setup")

  # From https://stackoverflow.com/questions/3096860/convert-time-string-expressed-as-numbermhdsw-to-seconds-in-python
  __secondsPerUnit = { "s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800 }
  def __convertToSeconds(value):
    if value[-1] in secondsPerUnit:
      return int(value[:-1]) * secondsPerUnit[value[-1]]
    raise argparse.ArgumentTypeError("%s is an invalid value" % value)

  def __process(self, args):
    components = urllib.parse.urlparse(self.settings["baseURL"] + "/config")
    connection = http.client.HTTPSConnection(components.hostname, port = components.port, key_file = self.settings["clientKey"], cert_file = self.settings["clientCert"])
    if not (args.max_files or args.cleanup or args.expiration or args.use_sqlite):
      try:
        connection.request("GET", components.path)
        response = connection.getresponse()
        if response.status == 200:
          jsonData = json.loads(response.read().decode('utf-8'))
          print(json.dumps(jsonData, indent=2))
        elif response.status == 401:
          self.log.error("Server refused unauthenticated requests. TransactionID: {}".format(response.getheader('SDTP-TransactionID', '')))
        elif response.status == 403:
          self.log.error("Server refused request because unauthorized. TransactionID: {}".format(response.getheader('SDTP-TransactionID','')))
        else:
          self.log.error("Unkonwn response from server ({}). TransactionID: {}".format(response.status, response.getheader('SDTP-TransactionID','')))
      except ssl.SSLCertificateError:
        self.log.error("Unable to verify remote server's certificate")
        exit(1)
    else:
      if args.max_files:
        self.__setConfig(connection, components.path + "/maxFiles/" + args.max_files, "Max Files")
      if args.cleanup:
        self.__setConfig(connection, component.path + "/cleanup/" + args.cleanup, "Cleanup")
      if args.expiration:
        self.__setConfig(connection, components.path + "/expiration/" + args.expiration, "Expiration")
      if args.use_sqlite:
        self.__setConfig(connection, components.path + "/database/sqlite", "SQLite")

  def __setConfig(connection, url, component):
    try:
      log.debug("Connecting to " + url)
      connection.request("PUT", url)
      response = connection.getresponse()
      if response.status == 204:
        self.log.info(component + " set")
      elif response.status == 401:
        self.log.error(component + " not set. Not authenticated. TransactionID: {}".format(response.getheader('SDTP-TransactionID','')))
      elif response.status == 403:
        self.log.error(component + " not set. Unauthorized. TransactionID: {}".format(response.getheader('SDTP-TransactionID', '')))
      else:
        self.log.error(component + " not set. Unkonwn response ({}). TransactionID: {}".format(response.status, respnose.getheader('SDTP-TransactionID', '')))
    except ssl.SSLCertificateError:
      self.log.error(component + " not set. Unable to verify remote server's certificate")
