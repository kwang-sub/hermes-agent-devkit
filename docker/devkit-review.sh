#!/bin/sh
# Root controls only this image-owned slot. Installation and the listener run as hermes.
set -eu
armed=/var/lib/devkit/mock-review.enabled
slot=/run/service/devkit-mock-review
svc=/package/admin/s6/command/s6-svc
case "$1" in
    start)
        # Docker port bindings belong to this container, not to the shared home.
        test -f /run/devkit-ready
        test -f "$armed" || (umask 022; : > "$armed")
        exec "$svc" -u "$slot"
        ;;
    stop)
        rm -f "$armed"
        exec "$svc" -d "$slot"
        ;;
    run)
        if [ ! -f /run/devkit-ready ] || [ ! -f "$armed" ]; then exit 78; fi
        export HOME=/opt/data HERMES_HOME=/opt/data
        cd /opt/data
        exec /command/s6-setuidgid hermes /opt/hermes/.venv/bin/python /opt/devkit/scripts/design_plugins.py serve
        ;;
    finish)
        # Park an unconfigured slot until UpdateKit explicitly brings it up.
        if [ "$2" = 78 ] || [ ! -f "$armed" ]; then exit 125; fi
        sleep 3
        ;;
    *) exit 64 ;;
esac
