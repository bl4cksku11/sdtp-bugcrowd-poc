
# SDTP - Deployments

This directory contains the files to deploy an SDTP instance via `docker-compose`

## Docker-Compose Deployments

To deploy SDTP via Docker Compose please have a look at the
[docker-compose.yaml](docker-compose.yaml) file. While the `docker-compose.yaml`
file contains samples for deploying `postgres` and `nginx`, these are just meant
as general suggestions. The actual installation will be very implementation 
dependent. This means you will likely have to make significant modifications to
how `postgres` and `nginx` are configured.

The `docker-compose.yaml` file should be adjusted according to the
deployment decisions you make. By default, without any modification, the deployment
will create only the SDTP component.

After the `docker-compose.yaml` and other configuration files have been configured, 
ensure you're in the `deploy` directory and run

```bash
docker-compose -p sdtp up
```
## Initialization

On first time installation, since there is no administrator user configured yet,
the first user to register with the endpoint will automatically be accepted and
configured with the `admin` role.

### Configuring a database

SDTP uses `pg_service` file to obtain information about how to connect to a database.
For more information please see the [PostgreSQL documentation](https://www.postgresql.org/docs/14/libpq-pgservice.html).

A sample `pg_service.conf` file is provided. This file is only needed on startup.
Once the service is running it can be erased as it contains credentials.


### Configuring a Webserver

SDTP relies on an external web server to perform client certificate validation and HTTPS 
termination. A sample configuration for `nginx` is provided in the `nginx.conf` file.


### Configuring SDTP

SDTP's configuration is stored in a YAML file. A sample is available in `sdtp.yaml`. 
After copying and modifying that file SDTP can be deployed with it and the file can be erased.
