FROM registry.modaps.eosdis.nasa.gov/infrastructure/aps/containers/mojo:4
LABEL maintainer="Navid.Golpayegani@nasa.gov"
COPY server/bin /home/aps/server/bin
COPY server/conf /home/aps/server/conf
COPY db /home/aps/db

USER aps

ENTRYPOINT ["/usr/bin/hypnotoad"]
CMD ["-f", "/home/aps/server/bin/startup.pl"]
