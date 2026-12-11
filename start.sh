#!/bin/sh
set -e

export SEARXNG_PORT=8081
export SEARXNG_BIND_ADDRESS=127.0.0.1

python3 /cors_proxy.py &
if command -v granian >/dev/null 2>&1; then
  exec granian --interface wsgi --host 127.0.0.1 --port 8081 searx.webapp:app
elif [ -x /usr/local/searxng/.venv/bin/granian ]; then
  exec /usr/local/searxng/.venv/bin/granian --interface wsgi --host 127.0.0.1 --port 8081 searx.webapp:app
else
  exec python3 -m granian --interface wsgi --host 127.0.0.1 --port 8081 searx.webapp:app
fi
