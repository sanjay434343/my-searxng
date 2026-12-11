#!/bin/sh
set -e

export SEARXNG_PORT=8081
export SEARXNG_BIND_ADDRESS=127.0.0.1

nginx -g "daemon off;" &
exec /usr/local/searxng/dockerfiles/docker-entrypoint.sh
