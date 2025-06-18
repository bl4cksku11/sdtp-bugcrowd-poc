# SDTP - Science Data Transfer Protocol

The purpose of the Science Data Transfer Protocol (SDTP) is to provide
a reliable mechanism to transfer files between Science Data Providers
and Subscribers.  Rather than individual user-driven file transfers,
its focus is to establish ongoing machine-to-machine data flow.

# Bug Reports and Code Contribution

The primary copy of SDTP is at https://gitlab.modaps.eosdis.nasa.gov/infrastructure/transfers/sdtp.
If you wish to contribute code, create issues, or ask for help please do so there. 
Other locations are automatic read only mirrors and are not monitored.

# Concepts

SDTP is a pull mechanism for allowing data `providers` to transfer data
to data `subscribers`. Data subscribers register data and pertinent metadata
with SDTP. Based on the `subscription` for the subscribers the data is added
to each subscriber's queue. Subscribers can query their file queue and download
the data. Subscribers can acknowledge receipt of files to have it removed from
their queue. A more detailed explanation is provided in the [documentation](doc).

# Requirements

SDTP is written in python and requires python 3. Additionally, SDTP requires a 
PostgreSQL database to store metdata. While SDTP can run as a standalone system
for testing purposes, an `nginx` or `apache` web server is required both for
performance and authentication.

The recommended way to obtain SDTP is via Docker images provided in our 
[Docker registry](https://gitlab.modaps.eosdis.nasa.gov/infrastructure/transfers/sdtp/container_registry/29).
However, source code tar balls are also available in the [releases area](https://gitlab.modaps.eosdis.nasa.gov/infrastructure/transfers/sdtp/-/releases)

The [documentation](doc) directory also provides sample files for 
deploying SDTP via Docker and Kubernetes.

## Python Libraries

The list of python libraries required to run the source code version is:

* APScheduler
* Flask - 2.0.1
* Flask_Migrate - 2.6.0
* Flask_SQLAlchemy - 2.5.1
* prometheus_client - 0.9.0
* psycopg2 - 2.9.2
* PyYAML - 6.0
* Requests - 2.28.2
* schema - 0.6.7


# Authentication

Every shop handles security and authentication differently.

The information provided to the deployment depends on what components are used
as part of this deployment vs. managed externally. If all components are managed
externally then no certificate information is needed by the deployment. However,
if all components are managed internally, then `HTTPS` server certificates, and
the `Certificate Authority` trusted for client certificates need to be provided 
to the deployment.

# LICENSE

Copyright © 2020 United States Government as represented by the
Administrator of the National Aeronautics and Space Administration. No
copyright is claimed in the United States under Title 17,
U.S.Code. All Other Rights Reserved.
