.nh .TH sdtp 1 .SH NAME sdtp - Client for Science Data Transfer Protocol
Client (SDTP) .SH SYNOPSIS .B sdtp .I command \[\fIoptions\fR\]
\[\fIarguments\fR\] .PP .B sdtp .OP \--help .OP \--dry-run .OP
\--verbose .OP \--version .OP \--cacert cacertfile .OP \--cert certfile
.OP \--key certkeyfile .OP \--scheme http\|https .OP \--server server
.OP \--base base .OP \--port port .OP \--config configfile
\[\fIcommand options\fR\] .I command \[\fIarguments\fR\] .PP .B sdtp .B
download .OP \--directory directory .OP \--retry interval .OP \--poll
interval .OP \--workers workers .PP .B sdtp .B put \fIfilename\fR .PP .B
sdtp .B upload .OP \--checksum \fIsha256\fR\|\fImd5\fR .OP \--location
prefix .OP \--tags
\fItag\fR=\fIvalue\fR[,\fItag\fR=\fIvalue\fR,...]\fIpath\fR
\[\fIpath\fR ...\] .PP .B sdtp .B monitor .OP \--checksum
\fIsha256\fR\|\fImd5\fR .OP \--location prefix .OP \--tags
\fItag\fR=\fIvalue\fR[,\fItag\fR=\fIvalue\fR,...]\fIdirectory\fR .PP .B
sdtp .B createAccounts \fIfilename\fR \[\fIfilename\fR ...\] .PP .B sdtp
.B addAccount .OP \--role \fIsubscriber\fR\|\fIprovider\fR\|\fIadmin\fR
\fIusername\fR .PP .B sdtp .B deleteAccount \fIusername\fR
\[\fIusername\fR ...\] .PP .B sdtp .B listAccounts .PP .B sdtp .B
addSubscription \fIusername\fR \fItag\fR=\fIvalue\fR .OP
\fItag\fR=\fIvalue\fR ... .PP .B sdtp .B deleteSubscription
\fIsubscriptionID\fR .OP \fIsubscriptionID\fR ... .PP .B sdtp .B
listSubscriptions \fIusername\fR .PP .B sdtp .B getConfig .PP .B sdtp .B
setConfig .OP \--maxfiles number .OP \--cleanup interval .OP
\--expiration interval .PP .B sdtp .B setDBType
\fIpostgres\fR\|\fIsqlite\fR .PP .B sdtp .B setCACertificate
\fIfilename\fR .PP .B sdtp .B setTLSCertificate
\fIcertificateFilename\fR \fIprivkeyFilename\fR .PP .B sdtp .B help .PP
.B sdtp .B command .B --help .PP .B sdtp .B version .SH DESCRIPTION .B
sdtp connects to the specified SDTP server, and performs various actions
to interact with the server. Global options are used to describe the
connection and authentication to connect with the server. Depending on
the connection creditials, some commands may not be permitted. .PP .SS
CONFIGURATION Almost every option can be placed in a configuration file.
Options in the configuration file are overridden by any command line
options. .PP The configuration file defaults to the file
\fB.sdtp.conf\fR in the user's home directory. That location can also be
set by the \fB\--config\fR command line option. If the configuration
file location is overridden by a command line option, any defaults
specified in the \fB.sdtp.conf\fR file in the user's home directory will
be ignored. .PP .SS CONNECTION The \fBscheme\fR, \fBserver\fR, and
\fBport\fR options are used to specify the SDTP server to connect to.
\fBscheme\fR can be either \fBhttp\fR or \fBhttps\fR (default).
\fBport\fR defaults to \fB80\fR for \fBhttp\fR and \fB443\fR for
\fBhttps\fR. Alternatively, \fBbase\fR can be instead used to specify
the entire URL base prefix, e.g. \fBhttps://my-server:8532/some/path\fR.
The protocol paths (\fI/sdtp/v1/...\fR) will be added to whatever base
URL prefix is specified. For most servers, that will be the standard
path, and the scheme and port defaults will be correct, so only the
server name itself will need to be specified, but \fBbase\fR may be
needed for non-standard paths. .SS AUTHENTICATION Authentication is
accomplished using X.509 certificates. The options \fBcacert\fR,
\fBcert\fR, and \fBkey\fR specify the filenames for the certificate
authority's certificate, the user's certificate, and the private key to
be used with the user's certificate. .SH COMMANDS .SS download Download
connects to the server, downloads the list of files for the user, then
downloads each file, checking the file size and checksum, finally
acknowledging each successful download to the server. .PP In general,
the client will download a single file from the server at a time.
Depending on the characteristics of the network connection between the
client and the server, it \fImay\fR be useful to perform multiple
simultaneous downloads. This can be accomplished with the
\fBworkers\fR option. It is highly recommended that you communicate with
those running the server prior to setting this too high. Once your
network connection is saturated, multiple simultaneous downloads can
actually have a detrimental effect. .PP By default, \fBsdtp\fR will get
the list of files, download them all, then exit. Alternatively, by
specifying the \fBpoll\fR option on the command line or in the
configuration file, the client will download all outstanding files then
wait for that duration before polling the server for new files again.
Polling will continue until you exit the client (usually with \fBCTRL +
C\fR). .PP If any file fails to successfully download, a message is
printed, and it is retried after 2 seconds to see if the error was
transient. After the first retry, further retries will be done after the
interval specified by the \fBretry\fR option or entry in the
configuration file. .PP This command requires that at least one
subscription has been set up for the user before being used. This
command works with any of the subscriber, provider, or admin roles. .PP
.SS put Uploads a list of file metadata to the server. It can take a
list of files in either YAML or JSON format. See FILES filelist. .PP
This command requires either the provider or admin role be assigned to
your user account on the server. .PP .SS upload Similar to \fBput\fR,
\fBupload\fR sends a list of file metadata to the server, but it
constructs the file list itself by examining files directly. If
directories are specified, each file inside the directory (and
subdirectories) are examined. Note this does not actually upload the
content of the files, just a description of them. Certain
characteristics of the file descriptions are governed by the
\fBchecksum\fR, \fBlocation\fR and \fBtag\fR options. .PP This command
requires either the provider or admin role be assigned to your user
account on the server. .PP .SS monitor Similar to \fBupload\fR,
\fBmonitor\fR takes a single directory name, and monitors that directory
for the creation of new files. Any new file beginning with "." will be
ignored. The new files are uploaded immediately, so copying a file in
will likely do the wrong thing, with the file being uploaded before it
has been completely written. Instead, create the file on the same
filesystem (either another directory on the same filesystem, or with a
filename beginning with "." in the monitored directory), then "mv" or
rename the file to the final name. .PP This command requires either the
provider or admin role be assigned to your user account on the server.
.PP .SS createAccounts Add or update accounts from a file. See FILES
accounts. .PP This command requires the admin role be assigned to your
user account on the server. .PP .SS addAccount Add accounts from command
line arguments. Only allows adding a user and setting their role. Does
not add subscriptions to the user. .PP This command requires the admin
role be assigned to your user account on the server. .PP .SS
deleteAccount Delete the specified username. .PP This command requires
the admin role be assigned to your user account on the server. .PP .SS
listAccounts List all accounts and their subscriptions. .PP This command
requires the admin role be assigned to your user account on the server.
.PP .SS addSubscription Adds a subscription to the specified user
account on the server. The user must already have been created on the
server for this command to work. .PP This command requires the admin
role be assigned to your user account on the server. .PP .SS
deleteSubscription Deletes the subscription with the specified ID from
the system, removing it from whatever user had that subscription. .PP
This command requires the admin role be assigned to your user account on
the server. .PP .SS listSubscriptions List all subscriptions that the
user specified has set up on the server, including the tags and the ID
of the subscriptions. .PP This command requires the admin role be
assigned to your user account on the server. .PP .SS getConfig Retrieves
the current server configuration from the server and displays it in YAML
format. .PP This command requires the admin role be assigned to your
user account on the server. .PP .SS setConfig Sets one or more of the
configuration options on the server to the specified value(s). .PP This
command requires the admin role be assigned to your user account on the
server. .PP .SS setDBType Sets the active database type used on the
server to either \fBsqlite\fR or \fBpostgres\fR. In general this should
only be done during the initial setup of the server. .PP This command
requires the admin role be assigned to your user account on the server.
.PP .SS setCACertificate Sets the certificate used by the certificate
authority to sign all of the user certificates used on the server. In
general this should only be done during the initial setup of the server,
as it will likely invalidate all user certificates currently in use. .PP
This command requires the admin role be assigned to your user account on
the server. .PP .SS setTLSCertificate Sets the TLS certificate and
private key used for encrypting communications to and from the server
over https. This is generally done as part of the initial setup of the
SDTP server, and must be done any time the server's certificate expires.
.PP This command requires the admin role be assigned to your user
account on the server. .PP .SS version Print the program's version. .PP
.SS help Print general program help information to the terminal. .SH
OPTIONS .SS General Options .TP .BR \--config \" \" \fIconfigfile\fR
Configuration filename, defaults to \fB\~/.sdtp.conf\fR. .TP .BR
\--scheme \" \" \fIhttp\fR\|\fIhttps\fR HTTP scheme, either
\fBhttp\fR or \fBhttps\fR (default). .TP .BR \--server \" \"
\fIserver\fR SDTP Server hostname. .TP .BR \--base \" \" \fIbase\fR SDTP
Server base URL prefix. .TP .BR \--port \" \" \fIport\fR SDTP Server
port. .TP .BR \--cacert \" \" \fIfilename\fR Certificate Authority
Certificate filename. .TP .BR \--cert \" \" \fIfilename\fR User
Certificate filename. .TP .BR \--key \" \" \fIfilename\fR User
Certificate key filename. .TP .BR \--verbose Verbose program output. .TP
.BR \--dry-run Dry-run, print actions instead of doing them. .TP .BR
\--help Print help information to the terminal. Used without a command,
this will print general information. Used with a command, this will
print command-specific information. .SS Download options .TP .BR
\--directory \" \" \fIdirectory\fR Directory to download new files into.
.TP .BR \--retry \" \" \fIinterval\fR A failure is always retried after
2 seconds to see if the second time will work. If both tries fail, the
file download will try again after the \fBretry\fR interval, which
defaults to 1 hour. The interval can be specified as a sequence of
decimal numbers, each with optional fraction and a unit suffix, such as
"10m", "2h30m", etc. Valid time units are "ns", "us", "ms", "s", "m",
"h". .TP .BR \--poll \" \" \fIinterval\fR Polling interval (default 0 =
no polling, run once only) The interval can be specified as a sequence
of decimal numbers, each with optional fraction and a unit suffix, such
as "10m", "2h30m", etc. Valid time units are "ns", "us", "ms", "s", "m",
"h" .TP .BR \--workers \" \" \fIworkercount\fR Number of parallel
download workers. .SS Upload options .TP .BR \--checksum \" \"
\fImd5\|sha256\fR Type of checksum to be calculated for the file(s)
being uploaded. .TP .BR \--location \" \" \fIprefix\fR Location field
prefix, default "file:///data/". This prefix is concatenated with the
filename to produce the value for the location field when uploading
files. .TP .BR \--tags \" \"
\fItag\fR=\fIvalue\fR[,\fItag\fR=\fIvalue\fR[, ...]\] Tag(s) to
associate with the files being uploaded. Multiple tags are separated by
commas. .SS Add account options .TP .BR \--role \" \"
\fIsubscriber\fR\|\fIprovider\fR\|\fIadmin\fR Set the role that the new
account on the server should be created with. .SS Set configuration
options .TP .BR \--maxfiles \" \" \fIvalue\fR Set the maximum number of
files that the server will return for one file download operation, per
attempt. .TP .BR \--cleanup \" \" \fIinterval\fR Set the interval
between cleanup passes on the server. The \fIinterval\fR must be
positive and can be expressed in terms of units such as "m", "s", or "h"
for minutes, seconds, and hours. .TP .BR \--expiration \" \"
\fIinterval\fR Set the interval that newly added files should be valid
for on the server, from the time when the file was added to the server
(if not overridden when adding the file). The \fIinterval\fR must be
positive and can be expressed in terms of units such as "m", "s", or "h"
for minutes, seconds, and hours. .SH FILES .B sdtp.conf .RS YAML (or
JSON) formatted configuration file of options, e.g.: .RS .nf scheme:
https server: my.sdtp.server.com port: 443 base:
https://my.sdtp.server.com/some/path cacert: /path/to/mycacert.pem cert:
/path/to/mycert.pem key: /path/to/mykey.pem verbose: true directory:
/directory/to/download/files/into retry: 10m poll: 4h30m workers: 4
checksum: sha256 location: http://mydataserver.com/data/ tag: Version:
"061" ShortName: "INS02A" .fi .RE .RE .PP .B accounts .RS YAML (or JSON)
formatted file listing the username (matching the DN from the user's
X.509 certificate), role ('admin', 'subscriber', or 'provider'), and an
optional subscription list. Each subscription comprises a set of
tag/value pairs for the subscription. .RS .nf - username: CN=adminuser
role: admin

-   username: CN=provideruser role: provider

-   username: CN=testuser role: subscriber subscription:
    -   Version: "061" ShortName: INS02A
    -   Version: "002" ShortName: INS03 .fi .RE .RE .PP .B filelist .RS
        YAML (or JSON) description file of files to be uploaded to the
        server. The server will assign a globally unique ID to the file
        when uploaded. .RS .nf
-   name: file.txt checksum: md5:98475036dc73d318982805bf4b16e8b2 size:
    16 location: file:///data/file.txt tags: Version: "061" ShortName:
    INS02A .fi .RE .RE .SH LICENSE Copyright \[u00A9\] 2020 United
    States Government as represented by the Administrator of the
    National Aeronautics and Space Administration. No copyright is
    claimed in the United States under Title 17, U.S.Code. All Other
    Rights Reserved.
