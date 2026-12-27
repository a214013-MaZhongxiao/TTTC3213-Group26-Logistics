"""Independent SQL check of the public Olist release, using only real rows."""
import csv
import json
import hashlib
import os
import sqlite3
import unittest
from pathlib import Path
from pipeline.clean import timing
from pipeline.weather import validate

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/cache/olist"
OUT = ROOT / "data" / ("with_weather" if os.getenv("WITH_WEATHER") else "olist_only")

def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)

def fields(name, keys, raw=True):
    filename = RAW / f"olist_{name}_dataset.csv" if raw else OUT / f"{name}.csv"
    cols = keys.split()
    for row in read(filename):
        yield tuple(row[k] for k in cols)

class Snapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = json.loads((OUT/"summary.json").read_text())
        cls.plan = json.loads((OUT/"weather_requests.json").read_text())
        db = cls.db = sqlite3.connect(":memory:")
        db.execute("create table raw(oid text primary key, status text, arrival text, due text)")
        db.executemany("insert into raw values(?,?,?,?)", fields("orders",
            "order_id order_status order_delivered_customer_date order_estimated_delivery_date"))
        db.execute("create table reviews(oid text, score integer)")
        db.executemany("insert into reviews values(?,?)", fields("order_reviews", "order_id review_score"))
        db.execute("create table clean(oid text primary key, grp text, days text, score text, state text, city text, due text, sellers integer)")
        db.executemany("insert into clean values(?,?,?,?,?,?,?,?)", fields("orders",
            "order_key delivery_group delay_days order_score state pilot_city estimated_date seller_count", False))

    def test_raw_order_grain(self):
        by_group = self.db.execute("""
        WITH scores AS (SELECT oid, avg(score) AS stars FROM reviews GROUP BY oid)
        SELECT CASE WHEN date(arrival)>date(due) THEN 'late' ELSE 'on_time' END AS grp,
               count(*), count(stars), avg(stars) FROM raw LEFT JOIN scores USING(oid)
        WHERE status='delivered' AND date(arrival) IS NOT NULL AND date(due) IS NOT NULL
        GROUP BY grp""").fetchall()
        self.assertEqual(len(by_group), 2)
        for group, total, rated, stars in by_group:
            selected = self.db.execute("""select count(*),count(nullif(score,'')),avg(nullif(score,''))
                from clean where grp=?""", (group,)).fetchone()
            self.assertEqual(selected[:2], (total,rated))
            self.assertAlmostEqual(selected[2], stars, places=8)
            self.assertEqual(self.summary["groups"][group],
                             dict(orders=total, rated=rated, mean_score=round(stars,4)))
        self.assertEqual(self.db.execute("select count(*) from clean").fetchone()[0],99441)
        self.assertEqual(self.summary["eligible"], 96470)
        self.assertEqual(self.summary["groups"]["late"]["orders"], 6534)

    def test_due_day_and_missing_dates(self):
        count = 0
        for row in read(RAW/"olist_orders_dataset.csv"):
            actual, due = row["order_delivered_customer_date"], row["order_estimated_delivery_date"]
            if row["order_status"] == "delivered" and actual[:10] == due[:10] and actual > due:
                count += 1
                self.assertEqual(timing("delivered",row["order_purchase_timestamp"],due,actual),("on_time",0))
        self.assertEqual(count,1292)
        self.assertEqual(self.db.execute("select count(*) from clean where days=''").fetchone()[0], 2971)
        self.assertEqual(self.db.execute("select count(*) from clean where grp='missing_delivery_date'").fetchone()[0],8)

    def test_sellers_do_not_multiply_orders(self):
        db = self.db
        db.execute("create table sellers(oid text, sid text, primary key(oid,sid))")
        db.executemany("insert into sellers values(?,?)",fields("order_sellers","order_key seller_key",False))
        self.assertEqual(db.execute("""select count(*) from clean left join
            (select oid, count(*) as n from sellers group by oid) using(oid)
            where sellers != coalesce(n,0)""").fetchone()[0],0)
        self.assertEqual(db.execute("select count(*) from clean where sellers>1").fetchone()[0],1278)

    def test_text_coverage_and_ids(self):
        eligible = sum(bool(t.strip() or b.strip()) for t,b in
                       fields("order_reviews","review_comment_title review_comment_message"))
        self.assertEqual(eligible,42687)
        ids=set()
        for k, txt in fields("review_text","review_key review_text",False):
            self.assertTrue(txt.strip() and len(k)==64)
            self.assertNotIn(k,ids)
            ids.add(k)
        self.assertEqual(len(ids),eligible)
        self.assertEqual(self.db.execute("select count(*) from clean join raw using(oid)").fetchone()[0],0)

    def test_weather_scope(self):
        expected = self.db.execute("""select state,city,count(*),min(due),max(due) from clean
              where city!='' and days!='' group by state,city order by count(*) desc""").fetchall()
        actual = [(p["state"],p["city"],p["eligible"],p["params"]["start_date"],p["params"]["end_date"])
                  for p in self.plan]
        self.assertEqual(actual,expected)
        self.assertEqual(sum(a[2] for a in actual),27903)
        if os.getenv("WITH_WEATHER"):
            db = self.db
            db.execute("create table weather(state text, city text, due text, primary key(state,city,due))")
            db.executemany("insert into weather values(?,?,?)",fields("weather","state pilot_city estimated_date",False))
            self.assertEqual(db.execute("""select count(*) from clean join weather using(state,city,due)
                where days!=''""").fetchone()[0],27903)

    @unittest.skipUnless(os.getenv("WITH_BRONZE"), "Requires a Bronze run")
    def test_bronze_source_copies(self):
        inventory = json.loads((OUT / "bronze.json").read_text())
        paths = list(RAW.glob("olist_*.csv"))
        paths.extend(RAW.parent / "weather" / q["filename"] for q in self.plan)
        self.assertEqual(len(inventory), 11)
        self.assertEqual(
            {(item["key"].split("/")[-1], item["bytes"], item["sha256"]) for item in inventory},
            {(p.name, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths},
        )
        self.assertEqual(self.summary["weather_rows"], 3379)

    def test_reject_wrong_api_payload(self):
        # An actual profile document is not a valid Open-Meteo response.
        with self.assertRaises(ValueError):
            validate((OUT/"profile.json").read_bytes(),self.plan[0])

if __name__ == "__main__":
    unittest.main()
