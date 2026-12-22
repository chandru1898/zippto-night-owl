"""Zippto Night Owl: clean the raw orders and answer the 12 questions.
Run from the project root: python notebooks/clean_and_answer.py"""
import json
from pathlib import Path
import pandas as pd

LAUNCH = pd.Timestamp("2026-09-28")
CITY = {"bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
        "mumbai": "Mumbai", "bombay": "Mumbai", "gurugram": "Gurugram",
        "gurgaon": "Gurugram", "hyderabad": "Hyderabad", "hyd": "Hyderabad"}

# ---------- cleaning ----------
raw = pd.read_csv("data/orders.csv")
log = [("Raw rows", len(raw))]
o = raw.copy()

# 1. timestamps: '...Z' rows are UTC, the rest are already IST
utc = o.created_at.str.endswith("Z")
ts = pd.to_datetime(o.created_at.str.rstrip("Z"), format="mixed")
o["ts"] = ts.where(~utc, ts + pd.Timedelta("5h30min"))
# 2. city spellings
o["city"] = o.city.str.strip().str.lower().map(CITY)
assert o.city.notna().all()
# 3. duplicates: same order_id (the same order is logged by both systems)
o = o.drop_duplicates("order_id")
dups = len(raw) - len(o)
log.append(("After removing duplicates", len(o)))
# 4. test orders
o = o[~o.is_test]
log.append(("After removing test orders", len(o)))
# 5. separate refunds (negative rows, id ends '-R') and keep delivered orders
ref = o[o.status == "REFUNDED"]
refunded = -ref.groupby(ref.order_id.str.removesuffix("-R")).gmv.sum()
d = o[o.status == "DELIVERED"].copy()
log.append(("Delivered orders", len(d)))
unmatched = (~refunded.index.isin(d.order_id)).sum()

d["refund"] = d.order_id.map(refunded).fillna(0)
d["band"] = (d.ts.dt.hour < 4).map({True: "night", False: "day"})
d["on_time"] = d.delivered_minutes <= d.promised_minutes

# ---------- unit economics ----------
cs = json.load(open("data/cost_sheet.json"))
rider = pd.read_csv("data/cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
d["net_rev"] = cs["gross_margin_on_goods"] * (d.gmv - d.discount) + d.delivery_fee
d["var_margin"] = d.net_rev - d.ts.dt.hour.map(rider) - cs["packaging_cost_per_order"]

s = d[d.ts >= LAUNCH].copy()
stores = pd.read_csv("data/stores.csv")
nights = (d.ts.max().normalize() - LAUNCH).days + 1
night_stores = stores[stores.night_enabled].groupby("city").size()
store_cost = night_stores * nights * cs["night_store_cost_per_store_per_night_inr"]

def margin(x, fixed):
    return (x.var_margin.sum() - fixed) / len(x)

night, day = s[s.band == "night"], s[s.band == "day"]
city_margin = pd.Series({c: margin(g, store_cost[c]) for c, g in night.groupby("city")}).sort_values()
exp = pd.read_csv("data/experiment_assignment.csv")
per_cust = night.groupby("customer_id").size()
exp["night_orders"] = exp.customer_id.map(per_cust).fillna(0)
per_user = exp.groupby("experiment_group").night_orders.mean()
lift = (per_user["free_delivery"] / per_user["control"] - 1) * 100

# ---------- the 12 answers, each with its query ----------
def two(night_value, day_value, unit=""):
    return f"night {night_value:.2f}{unit}, day {day_value:.2f}{unit}"

def q(expr):
    return eval(expr)

QUERIES = [
    ("Delivered orders after cleaning", "len(d)"),
    ("Net GMV by city since launch", "(s.gmv - s.refund).groupby(s.city).sum().sort_values(ascending=False).round(0).to_dict()"),
    ("Night share of orders (%)", "round((s.band == 'night').mean() * 100, 2)"),
    ("AOV (Rs)", "two(night.gmv.mean(), day.gmv.mean())"),
    ("On-time %", "two(night.on_time.mean() * 100, day.on_time.mean() * 100, '%')"),
    ("Contribution margin per order (Rs)", "two(margin(night, store_cost.sum()), margin(day, 0))"),
    ("City with most negative night margin", "city_margin.round(2).to_dict()"),
    ("Night repeat rate (%)", "round((per_cust >= 2).mean() * 100, 2)"),
    ("Refund rate (% of GMV)", "two(night.refund.sum() / night.gmv.sum() * 100, day.refund.sum() / day.gmv.sum() * 100, '%')"),
    ("Duplicate rows removed", "dups"),
    ("Raw rows stamped in UTC", "int(utc.sum())"),
    ("Night orders per assigned user", "f\"free {per_user['free_delivery']:.4f}, control {per_user['control']:.4f}, lift {lift:.2f}%\""),
]

lines = ["# Data quality", "", "| Step | Rows |", "|---|---|"]
lines += [f"| {a} | {b} |" for a, b in log]
lines += ["", f"UTC rows converted to IST: {utc.sum()}",
          f"City spellings mapped: {raw.city.nunique()} to 4",
          f"Refunds without a delivered order: {unmatched}",
          "", "# Answers", ""]
for i, (title, expr) in enumerate(QUERIES, 1):
    lines += [f"## {i}. {title}", "", f"**{q(expr)}**", "", "```python", expr, "```", ""]

Path("report").mkdir(exist_ok=True)
Path("report/answers.md").write_text("\n".join(lines), encoding="utf-8")
d.to_csv("data/clean_orders.csv", index=False)
print("\n".join(l for l in lines if l.startswith(("|", "**", "##", "UTC", "City", "Refunds"))))
