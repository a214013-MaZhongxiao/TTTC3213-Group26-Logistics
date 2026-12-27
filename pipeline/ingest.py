"""Read a public Olist release and keep unchanged source bytes in the local cache."""
import csv
import hashlib
import json
import shutil
import time
import zipfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

URL = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"
COLUMNS = {
    "orders": "order_id customer_id order_status order_purchase_timestamp order_delivered_customer_date order_estimated_delivery_date",
    "customers": "customer_id customer_state customer_city",
    "sellers": "seller_id seller_state",
    "order_items": "order_id order_item_id seller_id",
    "order_reviews": "review_id order_id review_score review_comment_title review_comment_message",
    "geolocation": "geolocation_lat geolocation_lng geolocation_city geolocation_state",
}

def check(ok, message):
    if not ok:
        raise ValueError(message)

def fetch(url, dest, limit):
    """No credentials. Retry temporary failures and never cache a partial response."""
    tmp = dest.with_suffix(".part")
    for attempt in range(3):
        try:
            req = Request(url, headers={"User-Agent": "TTTC3213-logistics/1.0"})
            with urlopen(req, timeout=60) as response, tmp.open("wb") as out:
                check(response.geturl().startswith("https://"), "Unexpected redirect")
                while True:
                    block = response.read(1024 * 256)
                    if not block:
                        break
                    out.write(block)
                    check(out.tell() <= limit, "Unexpected response size")
            tmp.replace(dest)
            return
        except (URLError, TimeoutError) as exc:
            if isinstance(exc, HTTPError) and exc.code < 500 and exc.code != 429:
                raise
            if attempt == 2:
                raise
            time.sleep(2 ** (attempt + 1))
        finally:
            tmp.unlink(missing_ok=True)

def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as src:
        for block in iter(lambda: src.read(2**20), b""):
            h.update(block)
    return h.hexdigest()

def get_csvs(folder, source=None):
    """Only extract the six CSVs needed for the agreed questions. No extractall."""
    folder.mkdir(parents=True, exist_ok=True)
    paths = {k: folder / f"olist_{k}_dataset.csv" for k in COLUMNS}
    manifest = json.loads(Path(__file__).with_name("olist_checksums.json").read_text())
    if source is None and all(p.is_file() for p in paths.values()):
        for path in paths.values():
            check(sha256(path) == manifest[path.name], f"Changed cache: {path.name}")
        return paths
    download = folder / "download.tmp"
    try:
        if source is None:
            fetch(URL, download, 100_000_000)
            source = download
        check(zipfile.is_zipfile(source), "Expected the public Olist ZIP. You can also use --zip PATH.")
        with zipfile.ZipFile(source) as archive:
            for path in paths.values():
                check(archive.namelist().count(path.name) == 1, "Missing or repeated: " + path.name)
                check(0 < archive.getinfo(path.name).file_size < 150_000_000, "Unexpected CSV size")
                tmp = path.with_suffix(".part")
                with archive.open(path.name) as raw, tmp.open("wb") as out:
                    shutil.copyfileobj(raw, out)
                check(sha256(tmp) == manifest[path.name], "Unexpected Olist release: " + path.name)
                tmp.replace(path)
    finally:
        download.unlink(missing_ok=True)
    return paths

def rows(paths, table, profile):
    path = paths[table]
    with path.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src, strict=True)
        fields = reader.fieldnames or []
        check(set(COLUMNS[table].split()) <= set(fields), "Columns changed: " + table)
        missing = dict.fromkeys(fields, 0)
        count = 0
        for r in reader:
            count += 1
            check(None not in r and None not in r.values(), f"Broken row in {table}: {count}")
            for k, v in r.items():
                if not v.strip():
                    missing[k] += 1
            yield r
        check(count > 0, "Empty source: " + table)
        profile[table] = {"rows": count, "bytes": path.stat().st_size,
                          "missing": missing, "sha256": sha256(path)}
