"""Margin by hour band, city and store, break-even and night demand.
Run: python notebooks/unit_economics.py (after clean_and_answer.py)"""
exec(open("notebooks/clean_and_answer.py", encoding="utf-8").read().replace("print(", "(lambda *a: None)("))

s["hour_band"] = pd.cut(s.ts.dt.hour, [-1, 3, 11, 16, 23],
                        labels=["Night", "Morning", "Afternoon", "Evening"]).astype(str)
s["cm"] = s.var_margin
is_night = s.hour_band == "Night"
s.loc[is_night, "cm"] -= s[is_night].city.map(store_cost / s[is_night].city.value_counts())
print(s.pivot_table(index="city", columns="hour_band", values="cm").round(2))

# store view, and the estimate if every user behaved like the control group
ratio = per_user["control"] / exp.night_orders.mean()
control_margin = night[night.customer_id.isin(exp[exp.experiment_group == "control"].customer_id)].var_margin.mean()
cost = cs["night_store_cost_per_store_per_night_inr"]
c = night.groupby("city").size() / night_stores / nights
print("Orders per store-night now:", c.round(1).to_dict())
print("Without free delivery:", (c * ratio).round(1).to_dict())
print("Break-even orders:", round(cost / control_margin, 1))
print("Profit per store-night without free delivery:", (c * ratio * control_margin - cost).round(0).to_dict())
g = night.groupby("store_id").var_margin.sum() - nights * cost
print("Stores covering night cost since launch:", g[g > 0].round(0).to_dict())
print("Total night contribution:", round(night.var_margin.sum() - store_cost.sum()))

# 4-week forecast: flat run-rate of the last 6 weeks
w = night.groupby((night.ts - LAUNCH).dt.days // 7 + 9).size()
print("Weekly night orders:", w.to_dict())
print("Forecast per week, weeks 17-20:", round(w.tail(6).mean()), "| without free delivery:", round(w.tail(6).mean() * ratio))
