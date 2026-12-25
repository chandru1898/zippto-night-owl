from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    return pd.read_parquet(Path(__file__).parent / "orders.parquet")

d = load()
st.title("Zippto Night Owl")

sb = st.sidebar
city = sb.multiselect("City", sorted(d.city.unique()))
band = sb.multiselect("Hour band", ["Night 00-04", "Morning 04-12", "Afternoon 12-17", "Evening 17-24"])
weeks = sb.slider("Week (night launched in week 9)", 1, 16, (9, 16))
group = sb.multiselect("Experiment group", ["free_delivery", "control"])
sb.caption("Empty filter = all. Night store cost is spread over night orders by city and week.")

f = d[d.week.between(*weeks)]
for col, chosen in [("city", city), ("band", band), ("group", group)]:
    if chosen:
        f = f[f[col].isin(chosen)]
if f.empty:
    st.warning("No orders for these filters.")
    st.stop()

def kpis(x):
    return {"Orders": len(x), "GMV (Rs lakh)": x.gmv.sum()/1e5, "AOV (Rs)": x.gmv.mean(),
            "Margin/order (Rs)": x.margin.mean(),
            "Repeat rate %": x.customer_id.value_counts().ge(2).mean() * 100,
            "On-time %": x.on_time.mean() * 100}

def table(col):
    return pd.DataFrame({k: kpis(g) for k, g in f.groupby(col)}).T.round(2)

for box, (name, value) in zip(st.columns(3)+st.columns(3), kpis(f).items()):
    box.metric(name, f"{value:,.0f}" if name in ("Orders", "GMV (Rs lakh)") else f"{value:,.2f}")

metric = st.selectbox("Chart metric", list(kpis(f)), index=3)
left, right = st.columns(2)
for box, col, title in [(left, "week", "By week"), (right, "hour", "By hour of day")]:
    t = table(col).reset_index(names=col)
    box.plotly_chart(px.bar(t, x=col, y=metric, title=title))

st.subheader("Drill-down: city, store, hour")
st.dataframe(table("city"))
c = st.selectbox("City to drill into", sorted(f.city.unique()))
f = f[f.city == c]
st.dataframe(table("store_id"))
s = st.selectbox("Store to drill into", sorted(f.store_id.unique()))
f = f[f.store_id == s]
st.dataframe(table("hour"))
