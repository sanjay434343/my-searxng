#!/bin/sh
set -e

export SEARXNG_PORT=8081
export SEARXNG_BIND_ADDRESS=127.0.0.1

python3 /cors_proxy.py &
exec granian --interface wsgi --host 127.0.0.1 --port 8081 searx.webapp:app
