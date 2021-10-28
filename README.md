# SDTP - Science Data Transfer Protocol

The purpose of the Science Data Transfer Protocol (SDTP) is to provide
a reliable mechanism to transfer files between Science Data Providers
and Subscribers.  Rather than individual user-driven file transfers,
its focus is to establish ongoing machine-to-machine data flow.

This repository includes:

* An [OpenAPI](doc/openapi.yaml) description of the SDTP API
* A reference SDTP server

# SDTP Reference Server

The SDTP core code is only responsible for managing the SDTP API endpoints
as described in the [OpenAPI documentation](doc/openapi.yaml)

# Requirements

SDTP core code requires several additional components that can be bundled
with SDTP or managed separately. These components are:

1. A Webserver (`nginx` or `apache`)
2. A Database (`postgres`)


## Webserver

The web server provides HTTPS termination, client certificate validations,
and authentication. Additionally, it is recommended that the webserver provide
the file download capability. The [deployment examples](deploy/) provide sample
configurations for `apache` and `nginx` web servers.

## Database

The `postgresql` server contains all the metadata used by SDTP. This includes
any user information, subscription information, files SDTP is managing, and any 
`tags`/`extras` associated with those files.

The database is automatically managed by SDTP and will be automatically upgraded.
A sample of how to install a postgresql database via Docker and Kubernetes is
provided in the [deploy documentation](deploy/)

# Customizing Server setup

The reference imlementation comes with several methods of deployment. Including
`docker-compose`, `docker`, and `Kubernetes`. These various deployment options 
are described in the [deploy](deploy/) directory.

Many different customizations are available. For example, the database could be
deployed on an independent host, multiple redundant servers may be desired, the
front-end authentication could be connected to site authentication, logging may
be customized and connected to site common logging if desired, etc.

Using these as a guide, the servers could even be deployed outside of
docker, running the servers directly by using the source code available in the
[server](server/) directory.

# Data Download

SDTP can provide file contents directly via SDTP or via the web browser. 

While not recommended due to performance, direct SDTP is the easiest method but will 
incur significant performance penalties. This is only recommended for testing purposes. 
In production environments it is recommended to offload data downloads to your web server 
(`nginx` or `apache`).

The method used for data download is dynamically selectable per file that is 
registered via the SDTP API.

## Download via SDTP

To direct download via SDTP, when registering a file the location should be set to
`file:/path/to/file`. When a request to retrieve a file is received, SDTP will stream 
the contents of tile file. SDTP will look for the file at `/path/to/file`.

This method is only recommended for testing as it is very inefficient. 


## Download via Browser

SDTP supports downloading files via the `nginx` or `apache` webserver. To use these 
methods, when registering a file, the location sould be set to `nginx:/path/to/file`
or `apache:/path/to/file` for `nginx` and `apache` respectively. 

These methods use the `X-Accel-Redirect` and `X-Sendfile` methods supported by those
servers. For more information see [here for nginx](https://www.nginx.com/resources/wiki/start/topics/examples/xsendfile/)
and [here for apache](https://tn123.org/mod_xsendfile/)

# Authentication

Every shop handles security and authentication differently.

The information provided to the deployment depends on what components are used
as part of this deployment vs. managed externally. If all components are managed
externally then no certificate information is needed by the deployment. However,
if all components are managed internally, then `HTTPS` server certificates, and
the `Certificate Authority` trusted for client certificates need to be provided 
to the deployment.

# Reference Server Installation / Configuration

See [the deploy examples](deploy/)

# LICENSE

Copyright © 2020 United States Government as represented by the
Administrator of the National Aeronautics and Space Administration. No
copyright is claimed in the United States under Title 17,
U.S.Code. All Other Rights Reserved.
