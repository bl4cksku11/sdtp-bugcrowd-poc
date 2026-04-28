# SDTP — Bugcrowd PoC Deploy

This repository is a **deploy-only fork** of the upstream
[NASA SDTP](https://gitlab.modaps.eosdis.nasa.gov/infrastructure/transfers/sdtp)
project. **No source code has been modified.** The only additions are at the
repository root and inside `poc/`:

```
docker-compose.yml      # postgres + sdtp services
poc/Dockerfile          # public-base build (replaces private NASA registry image)
poc/entrypoint.sh       # waits for postgres, starts sdtp
poc/pg_service.conf     # postgres connection config used by sdtp at startup
poc/postgres-init.sql   # creates sdtpdb on first postgres start
POC.md                  # this file
```

The upstream `docker/Dockerfile` and `deploy/docker/docker-compose.yaml` both
reference a private NASA container registry, so they cannot be used by an
external reviewer. The `poc/` overlay above builds the same source tree from a
public `ubuntu:22.04` base, with no changes to anything under `server/`, `db/`,
`doc/`, or `deploy/`.

## Deploy

```bash
git clone https://github.com/bl4cksku11/sdtp-bugcrowd-poc.git
cd sdtp-bugcrowd-poc
docker compose up --build
```

SDTP will be reachable at `http://localhost:18080`.

To tear down and wipe the postgres volume:

```bash
docker compose down -v
```

## First-time admin

Per upstream README: the **first user to register with the endpoint is
automatically promoted to `admin`**. Register a user before continuing with the
PoC steps.
