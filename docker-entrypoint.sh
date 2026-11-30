#!/bin/sh
set -eu

export DISPLAY="${DISPLAY:-:99}"
display_number="${DISPLAY#:}"

Xvfb "$DISPLAY" -screen 0 1920x1080x24 -ac +extension GLX +render -noreset &
xvfb_pid=$!

attempt=0
while [ ! -S "/tmp/.X11-unix/X${display_number}" ]; do
    if ! kill -0 "$xvfb_pid" 2>/dev/null; then
        echo "Xvfb failed to start on display ${DISPLAY}." >&2
        exit 1
    fi
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 50 ]; then
        echo "Timed out waiting for Xvfb display ${DISPLAY}." >&2
        exit 1
    fi
    sleep 0.1
done

fluxbox &
fluxbox_pid=$!
x11vnc -display "$DISPLAY" -forever -shared -localhost -nopw -rfbport 5900 &
x11vnc_pid=$!
websockify --web=/usr/share/novnc/ 6080 localhost:5900 &
websockify_pid=$!

sleep 0.5
for service in "Fluxbox:${fluxbox_pid}" "x11vnc:${x11vnc_pid}" "noVNC:${websockify_pid}"; do
    service_name="${service%%:*}"
    service_pid="${service#*:}"
    if ! kill -0 "$service_pid" 2>/dev/null; then
        echo "${service_name} failed to start." >&2
        exit 1
    fi
done

exec "$@"
