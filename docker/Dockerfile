FROM registry.modaps.eosdis.nasa.gov/infrastructure/aps/containers/mojo:5
LABEL maintainer="Navid.Golpayegani@nasa.gov"
COPY server/bin /home/aps/server/bin
COPY db /home/aps/db
COPY docker/libsqlite3-0_3.35.5-1_amd64.deb /root/
RUN dpkg -i /root/libsqlite3-0_3.35.5-1_amd64.deb
RUN mkdir /nginx

USER root

ENTRYPOINT ["/usr/bin/hypnotoad"]
CMD ["-f", "/home/aps/server/bin/startup.pl"]
