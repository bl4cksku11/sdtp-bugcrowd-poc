
# SDTP - Deployments

This directory contains the files to deploy an SDTP instance. Currently we support
one type of deployment:

  * `docker-compose`

In the future we may add more deployments, such as `kubernetes`.

## Docker-Compose Deployments

To deploy SDTP via Docker Compose please have a look at the
[docker-compose.yaml](docker-compose.yaml) file. At a minimum please read
all the lines containing `# CONFIG` as described. You will need to make several
decisions and configure accordingly:

1. Which components to include in deployment and which to maintain externally:
   The deployment consists of `nginx`, `database`, and `sdtp`. The `nginx` and
   `database` components can be run externally.
2. Which database to utilize. SDTP currently supports `PostgreSQL` and `SQLite`
   with `MariaDB` support to be added in the future.

The `docker-compose.yaml` file should be adjusted according to the
deployment decisions above. By default, without any modification, the deployment
will create all 3 components and use a `PostgreSQL` database.

After the `config` and `docker-compose.yaml` files have been configured, ensure you're
in the `deploy` directory and run

```bash
docker-compose -p sdtp up
```

If the system hasn't been configured it will start up with the public API endpoints
disabled and unauthenticated access. This is to allow for initialization.

## Initialization

An unconfigured SDTP instance will allow unauthenticated access to the `/config` endpoints
and disables all other endpoints until HTTPS and a Database are configured.

All the admin endpoints are in the [openapi.yaml](../doc/openapi.yaml) document.
At a minimum, a database and then at least one admin account need to be configured.

Once a database is configured public API endpoints are automatically enabled including the endpoint
to create accounts. Once at least one admin account is created, unauthenticated access is
automatically disabled.

In the examples below we will use `localhost` as the hostname for SDTP is running. We also use
the `HTTP` protocol. However, once both the nginx HTTPS and Client Certificate Authentication
configurations have been run it is best to switch to `HTTPS`.

Additionally, the examples below assume unauthenticated access. Once authentication is
enabled, a client certificate for an admin user is required to make changes to the configuration.
This can be done by adding options `--key /path/to/key.pem --cert /path/to/cert.pem` options to the
curl commands below.


### Configuring a database

The endpoints to configure a database are:

* `/config/database/sqlite`
* `/config/database/postgres`

#### Configuring SQLite database

To configure SDTP to use sqlite send a `PUT` request to `/config/database/sqlite`:

```bash
curl -X PUT http://localhost/sdtp/v1/config/database/sqlite
```

#### Configuring PostgreSQL database

To configure SDTP to use PostgreSQL send a `PUT` request to `/config/database/postgres`.
Additionally, the `connectString` URL request parameter is required to be defined for the
connection parameters.

For example, to configure postgres to connect as user `postgres` with password `pass` to host `pg-host`
and use the database `myDb` you'd run the following command:

```bash
curl -X PUT 'http://localhost/sdtp/v1/config/database/postgres?connectString=postgres:pass@pg-host/myDb'
```

### Configuring NGINX

If you're using the provided nginx server, you will need to provide it with certificates for HTTPS
communication as well as a CA chain for client certificate authentication.

#### Configuring HTTPS

To configure HTTPS you will need to provide SDTP with the private key and the public certificate for
HTTPS authentication. This can be accomplished via curl by running:

```bash
curl -X PUT http://localhost/sdtp/v1/config/nginx/tls -F 'cert=@cert.pem' -F 'key=@key.pem'
```

In this example, the `cert.pem` file contains the public certificate chain and `key.pem` contains the private key.

#### Configuring Client Certificate Authentication

Nginx needs to know which Certificate Authority to trust for client certificates. The CA can be configured by running:

```bash
curl -X PUT http://localhost/sdtp/v1/config/nginx/ca -F 'ca=@ca.pem'
```

In this example, the 'ca.pem' file contains the certificate for the Certificate Authority to trust.

### Configuring SDTP

These settings configure certain behaviors of SDTP such as how long files are kept or how frequently
files are cleaned up. Most of these values have sane defaults and don't need to be changed unless
you know what you're doing.

#### Configuring cleanup interval

By default, SDTP will perform a cleanup once a day. During cleanup it will remove
files that have reached maximum lifetime. A new value can be specified in seconds.
For example, to perform cleanup every 1 hour (3600 seconds) run:

```bash
curl -X PUT http://localhost/sdtp/v1/config/cleanup/3600
```

#### Configuring file expiration time

By default, SDTP will expire files after 6 months. A new value can be specified in seconds.
For example, to expire files after 1 day (86400 seconds) run:

```bash
curl -X PUT http://localhost/sdtp/v1/configu/expiration/86400
```

#### Configuring maximum file listing

By default, SDTP will not return a file listing larger than 10,000 files. This value can be
changed by running:

```bash
curl -X PUT http://localhost/sdtp/v1/config/maxFiles/1000
```

## Managing users and subscriptions

The following endpoints can be used to list, create, and delete accounts or subscriptions

**NOTE:** The username of the user must match the string of the Distinguished name
from the client certificate.

### Account Management

The endpoints under `/accounts` can be used to list, create and delete accounts. There are
3 types of accounts that can be created:

* admin
* subscriber
* provider

Admin accounts have full access to all endpoints. Subscriber accounts have the ability
to view files in their subscriptions. Download those files, and acknowledge them. Providers
can add new files to the system.

#### Listing users

To list all users and their roles:

```bash
curl 'http://localhost/sdtp/v1/accounts'
```

This will return a list of json objects with each user and their roles. Example:

```json
{
  "accounts" : [
    {
      "username" : "myUser",
      "role"     : "admin"
    },
    {
      "username" : "otherUser",
      "role"     : "subscriber"
    }
  ]
}
```

#### Creating an account

To create a user `test` with role `admin`:

```bash
curl -X PUT 'http://localhost/sdtp/v1/accounts?username=test&role=admin'
```

#### Deleting an account

To delete user `test`:

```bash
curl -X DELETE 'http://localhost/sdtp/v1/accounts?username=test'
```

### Subscription Management

The endpoints under `/subscriptions` are used for listing, adding, and removing
subscriptions for users

#### Listing subscriptions

To get the subscriptions for user `test`:

```bash
curl 'http://localhost/sdtp/v1/subscriptions?username=test'
```

The response will be subscriptions for that user. Each subscription will be assigned
a unique ID:

```json
{
  "87462a7e-0474-4dfe-b31c-d0596670e0d3": {
    "stream": "prod",
    "shortName": "INS02A",
    "version": "061"
  }
}
```

The above is a subscription with ID `87462a7e-0474-4dfe-b31c-d0596670e0d3` and the user
is subscribed to files that have all the listed tags.

#### Creating a subscription

To create a subscription for user `test` for files that have tag:
  * shortName = MOD04
  * version   = 051

```bash
curl -X PUT 'http://localhost/sdtp/v1/subscriptions?username=test&shortName=MOD04&version=051'
```

#### Deleting a subscriptions

To delete subscription with ID `87462a7e-0474-4dfe-b31c-d0596670e0d3`:

```bash
curl -X DELETE 'http://localhost/sdtp/v1/subscriptions/87462a7e-0474-4dfe-b31c-d0596670e0d3'
```
