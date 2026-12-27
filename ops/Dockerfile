FROM apache/airflow:2.10.5-python3.11
# Keep the data tools apart from Airflow's own dependencies.
RUN python -m venv /opt/airflow/tools && /opt/airflow/tools/bin/pip install --no-cache-dir \
    boto3==1.40.47 psycopg2-binary==2.9.10 numpy==1.26.4 onnxruntime==1.21.1 tokenizers==0.21.2 \
    dbt-core==1.9.8 dbt-postgres==1.9.0 Flask==3.1.1 gunicorn==23.0.0
