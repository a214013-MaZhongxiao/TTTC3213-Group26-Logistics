"""Prepare Olist orders and, optionally, daily weather for the five busiest cities."""
import argparse
import json
import os
import tempfile
from pathlib import Path

from pipeline.clean import process, token_factory
from pipeline.ingest import get_csvs
from pipeline.weather import plan_queries, collect

ROOT = Path(__file__).resolve().parent


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, help="Path to a public Olist ZIP")
    parser.add_argument("--weather", action="store_true", help="Require all five Open-Meteo responses")
    parser.add_argument("--s3", action="store_true", help="Read raw files back from the Bronze bucket")
    args = parser.parse_args()
    os.umask(0o077)
    base = ROOT / "data"
    base.mkdir(exist_ok=True)
    paths = get_csvs(base / "cache" / "olist", args.zip)
    profile, inventory, client = {}, [], None
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        dest = Path(tmp) / "silver"
        dest.mkdir()
        if args.s3:
            from pipeline.bronze import connect, store
            client = connect()
            paths = store(client, paths, "olist", Path(tmp), inventory)

        result, cities = process(paths, dest, token_factory(base), profile)
        plan = plan_queries(paths, cities, profile)
        result["weather_pilot_eligible"] = sum(c["eligible"] for c in plan)
        result["weather_rows"] = None
        if args.weather:
            result["weather_rows"] = collect(
                plan, base / "cache" / "weather", dest, profile, client, inventory)
        result["storage"] = "SeaweedFS" if args.s3 else "Local staging only"
        if inventory:
            save(dest / "bronze.json", inventory)
        save(dest / "profile.json", profile)
        save(dest / "summary.json", result)
        save(dest / "weather_requests.json", plan)
        # Only replace the previous export when all inputs pass validation.
        target = base / ("with_weather" if args.weather else "olist_only")
        previous = Path(tmp) / "previous"
        if target.exists():
            target.rename(previous)
        try:
            dest.rename(target)
        except BaseException:
            if previous.exists():
                previous.rename(target)
            raise
        print("Output:", target.relative_to(ROOT), "|", result["storage"])
        print(f"Orders: {result['unique_orders']:,} | Eligible: {result['eligible']:,} | "
              f"Text reviews: {result['counts']['has_text']:,}")
        for group in ("late", "on_time"):
            stats = result["groups"][group]
            print(f"{group}: {stats['orders']:,} orders, {stats['rated']:,} with scores, "
                  f"mean {stats['mean_score']:.2f}/5")
        if args.weather:
            print(f"Weather: {result['weather_rows']:,} city-days for "
                  f"{result['weather_pilot_eligible']:,} eligible orders")


if __name__ == "__main__":
    main()
