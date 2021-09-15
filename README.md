# SDTP - Science Data Transfer Protocol

The purpose of the Science Data Transfer Protocol (SDTP) is to provide
a reliable mechanism to transfer files between Science Data Providers
and Subscribers.  Rather than individual user-driven file transfers,
its focus is to establish ongoing machine-to-machine data flow.

This repository includes:

* An [OpenAPI](doc/openapi.yaml) description of the SDTP API
* A reference SDTP server

# SQLite Deprecation
**Warning:** We are planning on deprecating SQLite support. Please create
an issue if you have questions or concerns regarding this change.

# SDTP Reference Server

The reference implementation is made up of containers that implement
the protocol.

```mermaid
graph LR
  Subscriber((Subscriber))---|https://sdtp/| frontend
  subgraph docker
  frontend{{frontend<br/>nginx}}---|http://sdtp-server:8080| server
  server{{server<br/>mojo}}---|sql| database{{database<br/>}}
  end
  frontend---nginx.conf[/nginx.conf/]
  frontend---cert[(certificates)]
  database---dbdata[(dbdata<br/>volume)]
  frontend---data[(data<br/>volumes)]
  server---sdtp.conf
```

## Frontend

An `nginx` server provides HTTPS encryption and certification
validation and authentication for external users.  `nginx` uses the
`nginx.conf` file for configuration.  It also requires certificates
for the server and any authorized user.

After verifying the user's client certificate, the user's
Distinguished Name (DN) is extracted from the certificate and passed
to the backend servers in the `Cert-UID` header field.

Finally, if files are to be distributed directly from this server, one
or more data volumes should mounted under `/data`.  If all files to be
distributed are available on another server, this isn't needed, and
all file requests will be returned as redirects to the actual
location.

## Database

A `postgresql`, `SQLite`, or `MariaDB` (soon) server holding the subscriptions
and queue of files to go to each subscriber.  It requires a volume suitable for
storing the database content.

Upon startup the database is automatically initialized or upgraded as necessary.

## Server

Implements the primary SDTP protocol, getting the list of files for a
given subscriber and looking up individual files. A configuration file,
called `sdtp.conf`, is used to control various aspects of the server including
database type and connection.

# Customizing Server setup

The reference imlementation comes with several methods of deployment. Including
`docker-compose`, `docker`, `Kubernetes`, `PostgreSQL`, `SQLite`, and `MariaDB`
(soon). These various deployment options are described in the [deploy](deploy/)
directory.

Many different customizations are available. For example, the database could be
deployed on an independent host, multiple redundant servers may be desired, the
front-end authentication could be connected to site authentication, logging may
be customized and connected to site common logging if desired, etc.

Using these as a guide, the servers could even be deployed outside of
docker, running the servers directly by using the source code available in the
[server](server/) directory.

# Authentication

Every shop handles security and authentication differently.

This reference implementation uses an `nginx` front end to listen with `HTTPS`,
secured with a server certificate, and requires a client user certificate to
authenticate clients.

The information provided to the deployment depends on what components are used
as part of this deployment vs. managed externally. If all components are managed
externally then no certificate information is needed by the deployment. However,
if all components are managed internally, then `HTTPS` server certificates, and the `Certificate Authority` trusted for client certificates need to be provided to the deployment.

# Reference Server Installation / Configuration

[TBD]

# LICENSE

Copyright © 2020 United States Government as represented by the
Administrator of the National Aeronautics and Space Administration. No
copyright is claimed in the United States under Title 17,
U.S.Code. All Other Rights Reserved.
