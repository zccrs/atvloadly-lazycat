#!/bin/sh
set -eu

mkdir -p /run/dbus /run/avahi-daemon
rm -f /run/dbus/pid /run/avahi-daemon/pid

dbus-uuidgen --ensure
dbus-daemon --system --fork
avahi-daemon --daemonize --no-chroot

# Fail early if the private system bus or Avahi did not actually start.
i=0
while [ "$i" -lt 20 ]; do
    if [ -S /run/dbus/system_bus_socket ] && avahi-daemon --check; then
        break
    fi
    i=$((i + 1))
    sleep 0.25
done
avahi-daemon --check
export DBUS_SYSTEM_BUS_ADDRESS=unix:path=/run/dbus/system_bus_socket

exec /entrypoint.sh
