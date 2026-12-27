#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
mkdir -p data/logs
if [ ! -s data/stack.env ]; then
    python3 - <<'PY' > data/stack.env
import secrets
for key in ('DB_ADMIN','READER','ETL','SCHEDULER','BRONZE','WEBKEY'):
    print(key+'='+secrets.token_hex(24))
PY
fi
export RUN_UID="$(id -u)"
stack() { docker compose -f stack.yaml --env-file data/stack.env "$@"; }
exec_air() { stack exec -T airflow "$@"; }
prepare() {
    stack up -d --wait db bronze
    stack exec -T db psql -X -U postgres -d logistics -q < ops/roles.sql
    stack build airflow
}
case "${1:-start}" in
 prepare) prepare ;;
 start)
    prepare
    stack up -d --no-build airflow dashboard
    echo 'Ports: 8080 Airflow, 8501 Dashboard. The first daily run starts automatically.'
    ;;
 status)
    stack ps --format 'table {{.Service}}\t{{.Status}}'
    stack exec -T db psql -X -q -U g26_air -d orchestration < ops/status.sql
    python3 ops/progress.py
    ;;
 gold) stack exec -T db psql -X -q -U g26_read -d logistics < ops/show.sql ;;
 demo) exec_air airflow dags trigger delivery_performance ;;
 check) exec_air bash -c 'cd /project && /opt/airflow/tools/bin/python -m pipeline.verify' ;;
 logs) stack logs --tail 40 airflow dashboard ;;
 stop) stack stop ;;
 *) echo 'Choose start, status, demo, gold, check, logs or stop'; exit 1 ;;
esac
