"""Produce order, order-seller and review tables from a verified Olist snapshot."""
import csv
import hashlib
import hmac
import re
import secrets
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from statistics import mean
from .ingest import rows, check

def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.casefold().strip())
                   if not unicodedata.combining(c))

def scrub(text):
    # Reduce risk in free text. Names and street addresses can remain, so restrict access.
    text = " ".join(text.split())
    text = re.sub(r"(?i)\b(?:https?://|www\.)\S+|\S+@\S+|(?<!\w)@\w+", "[contact]", text)
    return re.sub(r"(?<!\d)(?:\+?\d[\s.()/+-]*){6,}\d", "[number]", text)

def token_factory(directory):
    path = directory / ".id-key"
    if not path.exists():
        with path.open("xb") as f:
            f.write(secrets.token_bytes(32))
    key = path.read_bytes()
    check(len(key) == 32, "Invalid local ID key")
    def token(kind, value):
        check(bool(value.strip()), f"Empty {kind} ID")
        return hmac.new(key, (kind + "|" + value).encode(), hashlib.sha256).hexdigest()
    return token

def timing(status, purchase, estimate, actual):
    bought = datetime.fromisoformat(purchase)
    due = datetime.fromisoformat(estimate).date()
    arrived = datetime.fromisoformat(actual) if actual else None
    check(due >= bought.date(), "Estimate before purchase")
    if status != "delivered":
        return "not_delivered", None
    if not arrived:
        return "missing_delivery_date", None
    check(arrived >= bought, "Delivery before purchase")
    # Olist sets the expected time to midnight. A parcel arriving that day is on time.
    days = (arrived.date() - due).days
    return ("late" if days > 0 else "on_time"), max(days, 0)

def put(file, fields, records):
    with file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(fields.split())
        writer.writerows(records)

def process(paths, dest, token, profile):
    def scan(table):
        return rows(paths, table, profile)
    customers = {}
    for r in scan("customers"):
        cid = r["customer_id"]
        check(cid and cid not in customers and r["customer_state"] and r["customer_city"], "Invalid customer")
        customers[cid] = (r["customer_state"], norm(r["customer_city"]))

    orders, counts, cities = {}, Counter(), Counter()
    for r in scan("orders"):
        oid = r["order_id"]
        check(oid not in orders and r["customer_id"] in customers, "Duplicate order or missing customer")
        state, city = customers[r["customer_id"]]
        status = r["order_status"]
        bought, due, actual = (r[k] for k in ("order_purchase_timestamp",
                              "order_estimated_delivery_date", "order_delivered_customer_date"))
        label, days = timing(status, bought, due, actual)
        counts[label] += 1
        if days is not None:
            cities[state, city] += 1
            counts["same_day_after_cutoff"] += (actual[:10] == due[:10] and actual > due)
        elif actual:
            counts["date_without_delivered_status"] += 1
        orders[oid] = (token("order", oid), status, bought[:10], due[:10], actual[:10], state,
                       city, label, days)
    del customers
    total = counts["late"] + counts["on_time"]
    check(total > 0, "No eligible deliveries")
    # Keep location detail only for the five pilot cities. All other destinations use state.
    top = dict(cities.most_common(5))
    spans = {}
    for _, _, _, due, _, state, city, _, days in orders.values():
        if days is not None and (state, city) in top:
            low, high = spans.get((state, city), (due, due))
            spans[state, city] = min(low, due), max(high, due)

    sellers = {}
    for r in scan("sellers"):
        sid = r["seller_id"]
        check(sid not in sellers and r["seller_state"], "Duplicate or invalid seller")
        sellers[sid] = (token("seller", sid), r["seller_state"])
    links, items = defaultdict(set), set()
    for r in scan("order_items"):
        oid, sid = r["order_id"], r["seller_id"]
        key = (oid, int(r["order_item_id"]))
        check(oid in orders and sid in sellers and key not in items, "Bad item key or orphan item")
        links[oid].add(sid)
        items.add(key)
    del items
    check(all(oid in links for oid, order in orders.items() if order[8] is not None),
          "Eligible delivery with no seller")
    put(dest / "order_sellers.csv", "order_key seller_key seller_state",
        ((orders[oid][0], *sellers[sid]) for oid, ids in links.items() for sid in sorted(ids)))
    scores, pairs, review_ids = defaultdict(list), set(), set()
    with (dest / "review_text.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["review_key","order_key","review_score","review_text"])
        for r in scan("order_reviews"):
            oid, rid = r["order_id"], r["review_id"]
            score = int(r["review_score"])
            check(bool(rid) and oid in orders and 1 <= score <= 5, "Invalid review or score")
            check((oid, rid) not in pairs, "Repeated order/review pair")
            pairs.add((oid, rid))
            review_ids.add(rid)
            scores[oid].append(score)
            title, body = r["review_comment_title"].strip(), r["review_comment_message"].strip()
            counts["body_present"] += bool(body)
            text = scrub(" ".join(t for t in [title, body] if t))
            if text:
                writer.writerow([token("review", oid + "|" + rid), orders[oid][0], score, text])
                counts["has_text"] += 1
    check(counts["has_text"] > 0, "No usable review text")
    rated = {oid: mean(values) for oid, values in scores.items()}
    def order_rows():
        for oid, rec in orders.items():
            region = rec[6] if (rec[5],rec[6]) in top else ""
            yield (*rec[:6], region, *rec[7:], len(links.get(oid, ())), rated.get(oid))
    put(dest / "orders.csv",
        "order_key status purchase_date estimated_date delivered_date state pilot_city delivery_group delay_days seller_count order_score",
        order_rows())
    groups = {}
    for group in ("late", "on_time"):
        vals = [rated[oid] for oid, rec in orders.items() if rec[7] == group and oid in rated]
        check(len(vals) > 0, "No scored orders for " + group)
        groups[group] = {"orders": counts[group], "rated": len(vals), "mean_score": round(mean(vals), 4)}
    return {
        "eligible": total, "late_percent": round(counts["late"] * 100 / total, 4),
        "groups": groups, "counts": dict(counts), "unique_orders": len(orders),
        "multi_seller_orders": sum(len(s) > 1 for s in links.values()),
        "multi_review_orders": sum(len(s) > 1 for s in scores.values()),
        "reused_review_id_rows": len(pairs) - len(review_ids),
        "orders_with_reviews": len(scores),
        "purchase_dates": [min(r[2] for r in orders.values()), max(r[2] for r in orders.values())]
    }, [(state, city, count, *spans[state,city]) for (state,city), count in top.items()]
