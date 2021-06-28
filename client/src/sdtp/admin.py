import argparse
import urllib
import requests
import ssl
import json
import re

class Admin:
  def __init__(self, parser, log, settings):
    self.settings      = settings
    self.parser        = parser
    self.log           = log
    self.subparsers    = self.parser.add_subparsers()
    self.accounts      = self.subparsers.add_parser('accounts', description="Manage active and pending accounts")
    self.subscriptions = self.subparsers.add_parser('subscriptions', description="Manage subscriptions of active accounts")

    self.accounts.set_defaults(func=self.__manageAccounts)
    self.accounts.add_argument("--rm-account", type=int, action="append", help="Remove registered account(s)")
    self.accounts.add_argument("--rm-pending", type=int, action="append", help="Remove pending account(s)")
    self.accounts.add_argument("--activate",   type=int,                  help="Activate pending account. Must specify --role")
    self.accounts.add_argument("--role",                                  help="Role to set for account")
    self.accounts.add_argument("--add",                  action="append", help="Add account(s). Must specify --role")

    self.subscriptions.set_defaults(func=self.__manageSubscriptions)
    self.subscriptions.add_argument("--uid",    type=int,                                 help="User ID of User", required=True)
    self.subscriptions.add_argument("--create", type=self.__validateTag, action="append", help="Create a new subscription with the provided key/value pair(s) as tags", metavar="key=value")
    self.subscriptions.add_argument("--rm",                              action="append", help="Delete existing subscription(s) from user")

  def __validateTag(self, value):
    if re.match(r"^.+=.+$", value):
      return value
    raise argparse.ArgumentTypeError("{} is not a key=value pair".format(value))

  def __manageSubscriptions(self, args):
    if not (args.create or args.rm):
      print(json.dumps(self.__listSubscriptions(args.uid), indent=2))
    if args.create:
      self.log.debug("Creating subscription for UID {}".format(args.uid))
      self.__createSubscription(args.uid, args.create)
    if args.rm:
      for id in args.rm:
        self.log.debug("Deleting subscription {} for UID {}".format(id,args.uid))
        self.__deleteSubscription(args.uid, id)

  def __listSubscriptions(self, uid):
    response = requests.get(
      self.settings["baseURL"] + "/accounts/{}/subscriptions".format(uid),
      cert = (self.settings["clientCert"], self.settings["clientKey"])
    )
    return self.__processRequest(response, 200)

  def __createSubscription(self, uid, tags):
    pattern = re.compile("^(.+)=(.+)$")
    tagParameters = {}
    for tag in tags:
      groups = pattern.search(tag)
      if groups:
        tagParameters[groups.group(1)] = groups.group(2)
    response = requests.put(
      self.settings["baseURL"] + "/accounts/{}/subscriptions".format(uid),
      cert = (self.settings["clientCert"], self.settings["clientKey"]),
      params = tagParameters
    )
    self.__processRequest(response, 204)

  def __deleteSubscription(self, uid, uuid):
    response = requests.delete(
      self.settings["baseURL"] + "/accounts/{}/subscriptions/{}".format(uid,uuid),
      cert = (self.settings["clientCert"], self.settings["clientKey"])
    )
    return self.__processRequest(response, 204)

  def __manageAccounts(self, args):
    if not (args.rm_account or args.rm_pending or args.activate):
      print(json.dumps(self.__listAccounts(args), indent=2))
    if args.activate:
      self.log.debug("Activating account ID {}".format(args.activate))
      if not args.role:
        self.log.error("Can't activate pending account. No role specified with --role")
        exit(1)
      allAccounts = self.__listAccounts(args)
      for acct in allAccounts["Pending Accounts"]:
        if acct["uid"] == args.activate:
          self.log.info("Activating {} as {}".format(acct["username"],args.role))
          self.__addAccount(acct["username"], args.role)
          self.log.info("Removing account from pending")
          self.__rmPending(acct["uid"])
    if args.rm_pending:
      for id in args.rm_pending:
        self.log.debug("Deleting pending account ID {}".format(id))
        self.__rmPending(id)
    if args.rm_account:
      for id in args.rm_account:
        self.log.debug("Deleting active account {}".format(id))
        self.__rmAccount(id)
    if args.add:
      if not args.role:
        self.log.error("Can't add account. No role specified with --role")
        exit(1)
      for name in args.add:
        self.__addAccount(name, args.role)

  def __rmAccount(self, id):
    response = requests.delete(
      self.settings["baseURL"] + "/accounts/{}".format(id),
      cert = (self.settings["clientCert"], self.settings["clientKey"])
    )
    self.__processRequest(response, 204)

  def __addAccount(self, username, role):
    response = requests.put(
      self.settings["baseURL"] + "/accounts",
      params = {'role': role, 'username': username},
      cert = (self.settings["clientCert"], self.settings["clientKey"])
    )
    self.__processRequest(response, 204)

  def __rmPending(self, uid):
    response = requests.delete(
      self.settings["baseURL"] + "/register/{}".format(uid),
      cert = (self.settings["clientCert"], self.settings["clientKey"])
    )
    self.__processRequest(response, 204)

  def __listAccounts(self, args):
    response = requests.get(
      self.settings["baseURL"] + "/register",
      cert = (self.settings["clientCert"], self.settings["clientKey"])
    )
    jsonData = {}
    jsonData["Pending Accounts"] = self.__processRequest(response, 200)
    response = requests.get(
      self.settings["baseURL"] + "/accounts",
      cert = (self.settings["clientCert"], self.settings["clientKey"])
    )
    jsonData["Active Accounts"] = self.__processRequest(response, 200)
    return jsonData

  def __processRequest(self,response, success):
    if response.status_code == success:
      return json.loads(response.text or 'null')
    else:
      errorData = {
        "status": response.status_code,
        "TransactionID": response.headers['SDTP-TransactionID']
      }
      self.log.error(json.dumps(errorData, indent=2))
      exit(1)
