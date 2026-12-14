ARG UPSTREAM_TAG=v0.8.9
FROM bitxeno/atvloadly:${UPSTREAM_TAG}

# LazyCat customization: private D-Bus + Avahi inside the container so mDNS
# discovery works without touching the microserver host services.
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
       avahi-daemon avahi-utils dbus \
    && rm -rf /var/lib/apt/lists/*

COPY avahi-daemon.conf /etc/avahi/avahi-daemon.conf
COPY entrypoint-mdns.sh /entrypoint-mdns.sh
RUN chmod 0755 /entrypoint-mdns.sh

ENTRYPOINT ["/entrypoint-mdns.sh"]