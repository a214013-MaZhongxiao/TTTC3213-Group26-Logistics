#!/usr/bin/env bash
# Usage: bash collect.sh from the repository root.
set -euo pipefail
cd "$(dirname "$0")"
umask 077
mkdir -p data
export RUN_UID="$(id -u)" RUN_GID="$(id -g)"
# A new local password per run. No port is exposed outside the Docker network.
BRONZE_SESSION=$(python3 -c 'import secrets; print(secrets.token_hex(24))')
export BRONZE_SESSION
docker compose build --quiet collect
trap 'docker compose stop -t 10 bronze >/dev/null' EXIT
docker compose run --rm -T collect
WITH_BRONZE=1 WITH_WEATHER=1 python3 -B -m unittest discover -s tests -v
