"""Build the small file the dashboard reads. Run: python dashboard/prepare.py"""
import json
import pandas as pd

d = pd.read_csv("data/clean_orders.csv", parse_dates=["ts"])
exp = pd.read_csv("data/experiment_assignment.csv").set_index("customer_id").experiment_group
cost = json.load(open("data/cost_sheet.json"))["night_store_cost_per_store_per_night_inr"]
stores = pd.read_csv("data/stores.csv")

d["week"] = (d.ts - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
d["hour"] = d.ts.dt.hour
d["band"] = pd.cut(d.hour, [-1, 3, 11, 16, 23],
                   labels=["Night 00-04", "Morning 04-12", "Afternoon 12-17", "Evening 17-24"]).astype(str)
d["group"] = d.customer_id.map(exp)

# night store cost: each city-week's cost spread over its night orders
night = (d.hour < 4) & (d.week >= 9)
weekly_cost = stores[stores.night_enabled].groupby("city").size() * 7 * cost
n = d[night].groupby(["city", "week"]).order_id.transform("size")
d["margin"] = d.var_margin
d.loc[night, "margin"] -= d[night].city.map(weekly_cost) / n

d[["city", "store_id", "customer_id", "week", "hour", "band", "group",
   "gmv", "margin", "on_time"]].to_parquet("dashboard/orders.parquet", index=False)
print("Saved dashboard/orders.parquet", len(d))
