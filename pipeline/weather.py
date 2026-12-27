"""Plan the five-city study. A network failure must never turn into zero rainfall."""
import hashlib
import json
import math
from datetime import date, timedelta
from statistics import median
from urllib.parse import urlencode
from .ingest import check, rows, fetch
from .clean import norm, put

BASE = "https://archive-api.open-meteo.com/v1/archive"
FIELDS = ["precipitation_sum", "temperature_2m_max"]

def plan_queries(paths, cities, profile):
    points = {(state,city): ([], []) for state,city,*_ in cities}
    for row in rows(paths, "geolocation", profile):
        key = row["geolocation_state"], norm(row["geolocation_city"])
        if key not in points:
            continue
        lat, lon = float(row["geolocation_lat"]), float(row["geolocation_lng"])
        if -34 <= lat <= 6 and -74 <= lon <= -34:
            points[key][0].append(lat)
            points[key][1].append(lon)
    plan = []
    for state, city, count, start, end in cities:
        lat, lon = points[state,city]
        check(len(lat) > 0, "Missing location: " + city)
        params = dict(latitude=round(median(lat), 3), longitude=round(median(lon), 3),
                      start_date=start, end_date=end, daily=",".join(FIELDS),
                      timezone="America/Sao_Paulo", models="era5")
        plan.append(dict(state=state, city=city, eligible=count, params=params,
                         url=BASE+"?"+urlencode(params)))
    return plan

def validate(raw, query):
    data = json.loads(raw)
    p = query["params"]
    check("daily" in data and not data.get("error"), "No Open-Meteo daily results")
    check(data.get("timezone") == p["timezone"], "Unexpected weather timezone")
    for axis in ("latitude","longitude"):
        check(abs(data[axis] - p[axis]) < 0.6, "Wrong weather grid")
    units = data["daily_units"]
    check(units[FIELDS[0]] == "mm" and units[FIELDS[1]] == "°C", "Unexpected units")
    start, end = (date.fromisoformat(p[k]) for k in ("start_date", "end_date"))
    days = [(start + timedelta(days=i)).isoformat() for i in range((end-start).days + 1)]
    d = data["daily"]
    check(days and d["time"] == days, "Missing, duplicate or unordered days")
    for key in FIELDS:
        check(len(d[key]) == len(days), "Incorrect length: " + key)
        check(all(type(v) in (int,float) and math.isfinite(v) for v in d[key]),
              "Missing or invalid weather readings: " + key)
    check(min(d[FIELDS[0]]) >= 0, "Negative precipitation")
    return [(query["state"], query["city"], day, rain, temp)
            for day, rain, temp in zip(days, d[FIELDS[0]], d[FIELDS[1]])]

def collect(plan, folder, dest, profile, client=None, inventory=None):
    folder.mkdir(parents=True, exist_ok=True)
    records, files = [], {}
    for query in plan:
        print("Checking weather for", query["city"], flush=True)
        id_ = hashlib.sha256(query["url"].encode()).hexdigest()[:16]
        path = folder / (query["state"] + "_" + id_ + ".json")
        if not path.exists():
            tmp = path.with_suffix(".pending")
            try:
                fetch(query["url"], tmp, 2_000_000)
                validate(tmp.read_bytes(), query)
                tmp.replace(path)
            finally:
                tmp.unlink(missing_ok=True)
        files[query["city"]] = path
        query["filename"] = path.name
    if client is not None:
        from .bronze import store
        files = store(client, files, "open-meteo", dest.parent, inventory)
    profile["weather"] = {}
    for query in plan:
        city = query["city"]
        path = files[city]
        values = validate(path.read_bytes(), query)
        profile["weather"][city] = {
            "days": len(values), "start": values[0][2], "end": values[-1][2],
            "bytes": path.stat().st_size, "missing": sum(v is None for row in values for v in row[3:]),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        records.extend(values)
    put(dest/"weather.csv", "state pilot_city estimated_date precipitation_mm max_temp_c", records)
    return len(records)
