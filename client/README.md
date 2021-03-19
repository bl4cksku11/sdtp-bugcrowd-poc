# Science Data Transfer Protocol (SDTP) client

The Science Data Transfer Protocol (SDTP) describes interactions with
an SDTP server that can be used to facilitate data file transfers
between a **provider** and a **subscriber**.  A third role called
**admin** is used with an ancillary protocol to manage the accounts of
**providers** and **subscribers**.

For convenience the commands for each of the three roles have been
combined into a single executable (`sdtp` for Unix and `sdtp.exe` for
Windows).

See the [man page](doc/sdtp.1.md) for more details on the
configuration, options and commands.

# Examples

See [example.conf](eg/example.conf) for example configuration file.

Note for most configuration options, the defaults are adequate, and
depending on the role of the user many not be needed at all.  Most
configuration options can also be overridden by command line options.

## Subscriber

```
sdtp download                        # download any new files and exit
sdtp download --poll 5m              # poll for new files every 5 minutes
sdtp download --workers 4            # Allow 4 simultaneous downloads

```

## Provider

```
sdtp put file.yaml                   # Send a prepared YAML file description
sdtp upload --tags X=Y some/file     # Send description for command line files
sdtp upload --tags X=Y,Z=W some/dir  # Send any files below a directory
sdtp monitor some/directory          # Upload descriptions of any new files
```

See [file.yaml](eg/file.yaml) for an example file description.  Can
also be JSON format.

### Admin

```
sdtp createAccounts eg/accounts
sdtp listAccounts
sdtp addAccount --role subscriber "CN=subscriberuser"
sdtp addSubscription "CN=testuser" X=Y
sdtp listSubscriptions "CN=testuser"
sdtp getConfig
sdtp setConfig --maxfiles 15000
```

See [accounts](eg/accounts) for an example of account descriptions.

# LICENSE

Copyright © 2020 United States Government as represented by the
Administrator of the National Aeronautics and Space Administration. No
copyright is claimed in the United States under Title 17,
U.S.Code. All Other Rights Reserved.
