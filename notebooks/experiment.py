"""Free delivery vs control. Run after clean_and_answer.py:
python notebooks/experiment.py"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

LAUNCH = pd.Timestamp("2026-09-28")
d = pd.read_csv("data/clean_orders.csv", parse_dates=["ts"])
e = pd.read_csv("data/experiment_assignment.csv").set_index("customer_id")
c = pd.read_csv("data/customers.csv").set_index("customer_id")
T = e.experiment_group == "free_delivery"

def per_user(x, col=None):
    g = x.groupby("customer_id")
    s = g.size() if col is None else g[col].sum()
    return s.reindex(e.index, fill_value=0).astype(float)

def compare(name, num, den=None):
    """Difference (free - control). den given = ratio metric (delta method)."""
    res = []
    for m in (T, ~T):
        y = num[m]
        if den is None:
            res.append((y.mean(), y.var() / len(y)))
        else:
            x = den[m]
            r = y.sum() / x.sum()
            res.append((r, (y - r * x).var() / len(y) / x.mean() ** 2))
    (t, vt), (k, vk) = res
    diff, se = t - k, np.sqrt(vt + vk)
    p = 2 * stats.norm.sf(abs(diff / se))
    return (f"| {name} | {t:.4f} | {k:.4f} | {diff:+.4f} | "
            f"{diff - 1.96 * se:+.4f} to {diff + 1.96 * se:+.4f} | {'<0.0001' if p < 0.0001 else format(p, '.3f')} |")

head = ["| Metric | Free | Control | Diff | 95% CI | p |", "|---|---|---|---|---|---|"]
out = ["# Experiment readout", "", "## 1. Randomisation"]
srm = stats.chisquare([T.sum(), (~T).sum()]).pvalue
city = stats.chi2_contingency(pd.crosstab(c.city.reindex(e.index), T)).pvalue
pre = d[d.ts < LAUNCH]
out += [f"Users: free {T.sum()}, control {(~T).sum()}. Sample ratio p = {srm:.3f}. City mix p = {city:.3f}.",
        "", "Before launch:", ""] + head
out += [compare("Orders per user", per_user(pre)),
        compare("GMV per user", per_user(pre, "gmv"))]

s = d[d.ts >= LAUNCH]
night, day = s[s.band == "night"], s[s.band == "day"]
n = per_user(night)
out += ["", "## 2. Effects since launch", ""] + head
out += [compare("Night conversion", (n > 0).astype(float)),
        compare("Night orders per user", n),
        compare("Night AOV (Rs)", per_user(night, "gmv"), n),
        compare("Night margin per order, before store cost (Rs)", per_user(night, "var_margin"), n),
        compare("Night margin per user, before store cost (Rs)", per_user(night, "var_margin")),
        compare("Day orders per user", per_user(day)),
        compare("Total margin per user, all hours (Rs)", per_user(s, "var_margin"))]

out += ["", "## 3. Novelty check: night orders per user by week", "",
        "| Week | Free | Control | Lift % | 95% CI of lift % |", "|---|---|---|---|---|"]
week = (night.ts - LAUNCH).dt.days // 7
lifts = []
for w in sorted(week.unique()):
    y = per_user(night[week == w])
    a, b = y[T], y[~T]
    r = a.mean() / b.mean()
    se = np.sqrt(a.var() / len(a) / a.mean() ** 2 + b.var() / len(b) / b.mean() ** 2)
    lifts.append((r - 1) * 100)
    out.append(f"| {w + 9} | {a.mean():.4f} | {b.mean():.4f} | {lifts[-1]:+.1f} | "
               f"{(r * np.exp(-1.96 * se) - 1) * 100:+.1f} to {(r * np.exp(1.96 * se) - 1) * 100:+.1f} |")
fit = stats.linregress(range(len(lifts)), lifts)
out += ["", f"Trend in lift: {fit.slope:+.2f} points per week (p = {fit.pvalue:.3f}).",
        f"First 4 weeks avg lift {np.mean(lifts[:4]):.1f}%, last 4 weeks {np.mean(lifts[-4:]):.1f}%."]

Path("report").mkdir(exist_ok=True)
Path("report/experiment.md").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
