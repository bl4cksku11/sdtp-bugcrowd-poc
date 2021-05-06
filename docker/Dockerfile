FROM registry.modaps.eosdis.nasa.gov/infrastructure/aps/containers/mojo:4
LABEL maintainer="Navid.Golpayegani@nasa.gov"
COPY server/bin /home/aps/server/bin
COPY db /home/aps/db
RUN mkdir /nginx

USER root

ENTRYPOINT ["/usr/bin/hypnotoad"]
CMD ["-f", "/home/aps/server/bin/startup.pl"]
