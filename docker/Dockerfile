FROM registry.modaps.eosdis.nasa.gov/infrastructure/aps/containers/flask:1.1
LABEL maintainer="Navid.Golpayegani@nasa.gov"

RUN apt-get update
RUN apt-get install -y --no-install-recommends python3-prometheus-client

COPY server/bin  /home/aps/bin
COPY server/conf /home/aps/conf
COPY db /home/aps/db
