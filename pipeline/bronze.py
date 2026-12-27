"""Store source files by content and read back the bytes used for analysis."""
import os
from pathlib import Path

import boto3
from botocore.config import Config

from .ingest import check, sha256

BUCKET = "group26-bronze"


def connect():
    client = boto3.client(
        "s3", endpoint_url="http://bronze:8333", region_name="us-east-1",
        aws_access_key_id="group26", aws_secret_access_key=os.environ["BRONZE_SESSION"],
        config=Config(s3={"addressing_style": "path"}, retries={"max_attempts": 7},
                      request_checksum_calculation="when_required"),
    )
    if BUCKET not in {b["Name"] for b in client.list_buckets()["Buckets"]}:
        client.create_bucket(Bucket=BUCKET)
    return client


def store(client, files, source, dest, inventory):
    folder = Path(dest) / source
    folder.mkdir(parents=True, exist_ok=True)
    result = {}
    for label, path in files.items():
        digest = sha256(path)
        key = f"{source}/{digest}/{path.name}"
        if not client.list_objects_v2(Bucket=BUCKET, Prefix=key)["KeyCount"]:
            with path.open("rb") as raw:
                client.put_object(Bucket=BUCKET, Key=key, Body=raw)
        output = folder / path.name
        response = client.get_object(Bucket=BUCKET, Key=key)
        with response["Body"] as body, output.open("wb") as f:
            for block in iter(lambda: body.read(1024 * 1024), b""):
                f.write(block)
        check(sha256(output) == digest, f"Bronze copy differs from {path.name}")
        inventory.append(dict(bucket=BUCKET, key=key, sha256=digest, bytes=output.stat().st_size))
        result[label] = output
    print(f"Bronze: {len(result)} {source} files verified in s3://{BUCKET}")
    return result
