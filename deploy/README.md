# SDTP - Deployments

This directory contains the files to deploy an SDTP instance. Currently we support
one type of deployment:

  * `docker-compose`

In the future we will add more deployments, such as `kubernetes`.

## Docker-Compose Deployments

To deploy SDTP via Docker Compose please have a look at the [config](config) file
and the [docker-compose.yaml](docker-compose.yaml) file. At a minimum please read
all the lines containing `# CONFIG` as described. You will need to make several
descisions and configure accordingly:

1. Which components to included in deployment and which to maintain externally:
   The deployment consists of `nginx`, `database`, and `sdtp`. The `nginx` and
   `database` components can be run externally.
2. Which database to utilize. SDTP currently supports `PostgreSQL` and `SQLite`
   with `MariaDB` support to be added.

The `config` and `docker-compose.yaml` file should be adjusted according to the
deployment decisions above. By default, without any modification, the deployment
will create all 3 components and use a `PostgreSQL` database.

After the `config` and `docker-compose.yaml` files have been configured, ensure you're
in the `deploy` directory and run

```bash
docker-compuse -p sdtp up
```

The various components should be started and configured. The nginx component will
not start up until certificates and configuration file are installed.

You can copy the server and trusted CA for client certs by running the commands

```bash
docker cp <path to server cert> sdtp_nginx_1:/etc/nginx/certs/cert.pem
docker cp <path to server key> sdtp_nginx_1:/etc/nginx/certs/key.pem
docker cp <path to trusted client CA> sdtp_nginx_1:/etc/nginx/certs/client_ca.pem
docker cp nginx.conf sdtp_nginx_1:/etc/nginx/sdtp.conf
```

At this point the nginx service should start within a few seconds.
