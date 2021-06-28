# Science Data Transfer Protocol (SDTP) client

The Science Data Transfer Protocol (SDTP) describes interactions with
an SDTP server that can be used to facilitate data file transfers
between a **provider** and a **subscriber**.  A third role called
**admin** is used with an ancillary protocol to manage the accounts of
**providers** and **subscribers**.

For convenience the commands for each of the three roles have been
combined into a single executable (`sdtpctl`).

# Usage

`sdtpctl` is divided into several global options, sub commands, and
sub command specific options. These can be viewed by providing the 
`--help` argument.

To get a list of global options and available sub commands:
```
sdtpctl --help
```

To get a list of sub command specific options run
```
sdtpctl <sub command> --help
```
For example
```
sdtpctl config --help
```

# LICENSE

Copyright © 2020 United States Government as represented by the
Administrator of the National Aeronautics and Space Administration. No
copyright is claimed in the United States under Title 17,
U.S.Code. All Other Rights Reserved.
