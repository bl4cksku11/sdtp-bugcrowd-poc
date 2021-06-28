import os

class Download:
  def __init__(self, parser, log, settings):
    self.settings = settings
    self.parser   = parser
    self.log      = log
    self.parser.set_defaults(func=self.__download)
    self.parser.add_argument("--workers", type=int, default=1,           help="Maximum number of workers to use for downloading")
    self.parser.add_argument("--retry",   type=int, default=2,           help="Number of seconds to wait before retries")
    self.parser.add_argument("--poll",    type=int, default=None,        help="If set, program will never quite and check for new files every poll interval")
    self.parser.add_argument("--dir",               default=os.getcwd(), help="Directory to use fo downloading.")

  def __download(self, args):
    pass
