"""Daily replay of a public, fixed historical release."""
from datetime import datetime, timedelta, timezone
from airflow import DAG
from airflow.operators.bash import BashOperator

with DAG('delivery_performance', start_date=datetime(2025,1,1,tzinfo=timezone.utc),
         schedule='0 18 * * *', catchup=False, max_active_runs=1,
         default_args={'retries':2,'retry_delay':timedelta(seconds=30)},
         tags=['group26','logistics']) as dag:
    def step(name, command):
        return BashOperator(task_id=name, bash_command=(
            'set -eu; cd /project; export PATH=/opt/airflow/tools/bin:$PATH; '
            'unset PYTHONPATH; '+command), do_xcom_push=False,
            execution_timeout=timedelta(minutes=60))

    raw = step('collect_bronze_and_clean', 'python run.py --weather --s3')
    quality = step('check_source_and_silver', 'WITH_BRONZE=1 WITH_WEATHER=1 python -m unittest discover -s tests -v')
    load = step('load_postgres', 'python -m pipeline.load')
    ai = step('embed_and_tag_reviews', 'python -m pipeline.embed')
    audit = step('compare_30_labels', 'python -m pipeline.evaluate')
    gold = step('build_and_test_gold', 'tmp=$(mktemp -d); cp -R warehouse "$tmp"/; dbt build --project-dir "$tmp"/warehouse --profiles-dir "$tmp"/warehouse --threads 2')
    verify = step('verify_data_and_roles', 'python -m pipeline.verify')
    raw >> quality >> load >> ai >> audit >> gold >> verify
