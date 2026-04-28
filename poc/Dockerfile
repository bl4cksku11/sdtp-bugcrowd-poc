FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip \
    libpq-dev postgresql-client \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir \
    werkzeug==2.0.3 \
    flask==2.0.3 \
    flask-sqlalchemy==2.5.1 \
    flask-migrate==3.1.0 \
    SQLAlchemy==1.4.46 \
    alembic==1.7.7 \
    psycopg2-binary==2.9.9 \
    pyyaml==6.0.1 \
    schema==0.7.5 \
    APScheduler==3.10.4 \
    prometheus_client==0.9.0 \
    requests==2.31.0

RUN mkdir -p /etc/postgresql-common /app/conf

# Build context = repo root — paths below are relative to that
COPY server/bin   /app/bin
COPY server/conf  /app/conf
COPY db           /app/db
COPY poc/pg_service.conf  /etc/postgresql-common/pg_service.conf
COPY poc/entrypoint.sh    /entrypoint.sh

RUN chmod +x /entrypoint.sh

WORKDIR /app/bin
EXPOSE 8080

ENTRYPOINT ["/entrypoint.sh"]
