FROM python:3.11-slim-bookworm
RUN python -m pip install --no-cache-dir boto3==1.40.47
