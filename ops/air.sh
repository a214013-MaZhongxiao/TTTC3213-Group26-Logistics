set -eu
airflow db migrate
airflow scheduler &
scheduler=$!
airflow webserver &
server=$!
trap 'kill "$scheduler" "$server" 2>/dev/null || true' TERM EXIT
wait -n
