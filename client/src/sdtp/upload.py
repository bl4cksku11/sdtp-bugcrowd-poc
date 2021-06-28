import argparse
import os
import hashlib
import re
import requests

class Upload:
  def __init__(self, parser, log, settings):
    self.settings = settings
    self.parser   = parser
    self.log      = log
    self.parser.set_defaults(func=self.__upload)
    self.parser.add_argument("--checksum", choices=["md5","sha256"],     default="md5",     help="Checksum algorithm to use for file")
    self.parser.add_argument("--location", type=self.__validateLocation,                    help="Location for file on server. Can be file://, http://, nginx://, apache://", required=True)
    self.parser.add_argument("--tag",      type=self.__validateTag,      action="append",   help="Tag(s) to associate with the file being uploaded. Can be used multiple times", metavar="key=value")
    self.parser.add_argument("file",                                                        help="File to register with SDTP")

  def __validateTag(self, value):
    if re.match(r"^.+=.+$", value):
      return value
    raise argparse.ArgumentTypeError("{} is not a key=value pair".format(value))

  def __validateLocation(self, value):
    if value.startswith("file://") or value.startswith("http://") or value.startswith("apache://") or value.startswith("nginx://"):
      return value
    raise argparse.ArgumentTypeError("{} does not start with file:// http:// nginx:// or apache://".format(value))

  def __computeMD5(self, file):
    chksum = hashlib.md5()
    with open(file, "rb") as f:
      for chunk in iter(lambda: f.read(4096), b""):
        chksum.update(chunk)
    return chksum.hexdigest()

  def __computeSHA256(self, file):
    chksum = hashlib.sha256()
    with open(file, "rb") as f:
      for chunk in iter(lambda: f.read(4096), b""):
        chksum.update(chunk)
    return chksum.hexdigest()

  def __upload(self, args):
    fileList = []
    fileInfo = {}
    fileInfo["name"]     = os.path.basename(args.file)
    fileInfo["location"] = args.location
    fileInfo["size"]     = os.path.getsize(args.file)
    if args.checksum == "md5":
      fileInfo["checksum"] = "md5:" + self.__computeMD5(args.file)
    elif args.checksum == "sha256":
      fileInfo["checksum"] = "sha256:" + self.__computeSHA256(args.file)
    fileInfo["tags"] = {}
    pattern = re.compile("^(.+)=(.+)$")
    for tag in args.tag:
      groups = pattern.search(tag)
      if groups:
        fileInfo["tags"][groups.group(1)] = groups.group(2)
    fileList.append(fileInfo)
    response = requests.put(
      self.settings["baseURL"] + "/files",
      cert = (self.settings["clientCert"], self.settings["clientKey"]),
      data = fileList
    )
    if response.status_code != 204:
      errorData = {
        "status": response.status_code,
        "TransactionID": response.headers['SDTP-TransactionID']
      }
      self.log.error(json.dumps(errorData, indent=2))
      exit(1)
