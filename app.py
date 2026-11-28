"""Executive BI Dashboard - Retail Sales (Streamlit + Plotly)."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# ---------------------------------------------------------------------------
# Page setup
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Executive Retail BI Dashboard",
    page_icon="📊",
    layout="wide",
)

DATA_PATH = Path(__file__).parent / "data" / "retail_sales.csv"


# ---------------------------------------------------------------------------
# Data loading (cached)
# ---------------------------------------------------------------------------
@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    if not path.exists():
        st.error(f"File not found: {path}")
        st.stop()

    try:
        df = pd.read_csv(path, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(path, encoding="latin1")

    # Normalize column names: "Order Date" -> "order_date", "Sub-Category" -> "sub_category"
    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(" ", "_", regex=False)
        .str.replace("-", "_", regex=False)
    )

    if "order_date" not in df.columns:
        st.error(f"Column 'order_date' not found. Available columns: {list(df.columns)}")
        st.stop()

    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    df = df.dropna(subset=["order_date"])
    df["margin_pct"] = (df["profit"] / df["sales"]).where(df["sales"] != 0, 0) * 100
    return df


df = load_data(DATA_PATH)

# ---------------------------------------------------------------------------
# Sidebar filters (4 filters)
# ---------------------------------------------------------------------------
st.sidebar.header("🔎 Filters")

min_date = df["order_date"].min().date()
max_date = df["order_date"].max().date()

date_range = st.sidebar.date_input(
    "Order date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

regions = st.sidebar.multiselect(
    "Region", sorted(df["region"].dropna().unique()), default=sorted(df["region"].dropna().unique())
)
categories = st.sidebar.multiselect(
    "Category", sorted(df["category"].dropna().unique()), default=sorted(df["category"].dropna().unique())
)
segments = st.sidebar.multiselect(
    "Customer segment",
    sorted(df["segment"].dropna().unique()),
    default=sorted(df["segment"].dropna().unique()),
)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    st.info("Please select both a start date and an end date.")
    st.stop()

base_mask = (
    df["region"].isin(regions)
    & df["category"].isin(categories)
    & df["segment"].isin(segments)
)
start_ts, end_ts = pd.Timestamp(start_date), pd.Timestamp(end_date)
filtered = df[base_mask & df["order_date"].between(start_ts, end_ts)]

if filtered.empty:
    st.title("📊 Executive Retail BI Dashboard")
    st.warning(
        "No data matches the current filters. "
        "Try widening the date range or selecting more regions / categories / segments."
    )
    st.stop()

period_days = (end_ts - start_ts).days + 1
prev_start = start_ts - pd.Timedelta(days=period_days)
prev_end = start_ts - pd.Timedelta(days=1)
previous = df[base_mask & df["order_date"].between(prev_start, prev_end)]


def kpis(data: pd.DataFrame) -> dict:
    sales = data["sales"].sum()
    profit = data["profit"].sum()
    orders = data["order_id"].nunique()
    return {
        "sales": sales,
        "profit": profit,
        "margin": (profit / sales * 100) if sales else 0.0,
        "orders": orders,
        "aov": (sales / orders) if orders else 0.0,
    }


cur = kpis(filtered)
prev = kpis(previous) if not previous.empty else None


def pct_delta(key: str):
    if prev is None or prev[key] == 0:
        return None
    return f"{(cur[key] - prev[key]) / prev[key] * 100:+.1f}%"


# ---------------------------------------------------------------------------
# Header + KPI cards (5 KPIs)
# ---------------------------------------------------------------------------
st.title("📊 Executive Retail BI Dashboard")
st.caption(
    f"Showing {len(filtered):,} orders from {start_date:%b %d, %Y} to {end_date:%b %d, %Y}. "
    "Deltas compare with the previous period of the same length."
)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Sales", f"${cur['sales']:,.0f}", pct_delta("sales"))
c2.metric("Total Profit", f"${cur['profit']:,.0f}", pct_delta("profit"))
margin_delta = None if prev is None else f"{cur['margin'] - prev['margin']:+.1f} pp"
c3.metric("Profit Margin", f"{cur['margin']:.1f}%", margin_delta)
c4.metric("Orders", f"{cur['orders']:,}", pct_delta("orders"))
c5.metric("Avg Order Value", f"${cur['aov']:,.0f}", pct_delta("aov"))

st.divider()

# ---------------------------------------------------------------------------
# Visuals (4 interactive Plotly charts)
# ---------------------------------------------------------------------------
left, right = st.columns(2)

monthly = (
    filtered.set_index("order_date")[["sales", "profit"]]
    .resample("MS")
    .sum()
    .reset_index()
)
fig_trend = px.line(
    monthly,
    x="order_date",
    y=["sales", "profit"],
    markers=True,
    title="Monthly Sales & Profit Trend",
    labels={"order_date": "Month", "value": "Amount ($)", "variable": "Metric"},
)
fig_trend.update_layout(legend_title_text="", hovermode="x unified")
left.plotly_chart(fig_trend, use_container_width=True)

by_cat = filtered.groupby("category", as_index=False)[["sales", "profit"]].sum()
fig_cat = px.bar(
    by_cat,
    x="category",
    y=["sales", "profit"],
    barmode="group",
    title="Sales vs Profit by Category",
    labels={"category": "Category", "value": "Amount ($)", "variable": "Metric"},
)
fig_cat.update_layout(legend_title_text="")
right.plotly_chart(fig_cat, use_container_width=True)

left2, right2 = st.columns(2)

by_disc = (
    filtered.groupby("discount", as_index=False)
    .agg(avg_margin=("margin_pct", "mean"), orders=("order_id", "count"))
)
by_disc["discount_label"] = (by_disc["discount"] * 100).round(0).astype(int).astype(str) + "%"
fig_rel = px.scatter(
    by_disc,
    x="discount",
    y="avg_margin",
    size="orders",
    hover_data={"discount_label": True, "orders": True, "discount": False},
    title="Relationship: Discount vs Average Profit Margin",
    labels={"discount": "Discount", "avg_margin": "Avg profit margin (%)"},
)
fig_rel.update_xaxes(tickformat=".0%")
left2.plotly_chart(fig_rel, use_container_width=True)

fig_tree = px.treemap(
    filtered,
    path=[px.Constant("All"), "category", "sub_category"],
    values="sales",
    color="margin_pct",
    color_continuous_scale="RdYlGn",
    title="Drilldown: Sales by Category > Sub-category (color = margin %)",
)
right2.plotly_chart(fig_tree, use_container_width=True)

st.divider()

# ---------------------------------------------------------------------------
# Automated insight callout
# ---------------------------------------------------------------------------
top_cat = by_cat.sort_values("sales", ascending=False).iloc[0]
sub = filtered.groupby("sub_category")[["sales", "profit"]].sum()
sub["margin"] = sub["profit"] / sub["sales"] * 100
worst_sub = sub["margin"].idxmin()
reg = filtered.groupby("region")["profit"].sum()
best_region = reg.idxmax()

low_disc = filtered[filtered["discount"] < 0.20]
high_disc = filtered[filtered["discount"] >= 0.20]
if not low_disc.empty and not high_disc.empty:
    lm = low_disc["profit"].sum() / low_disc["sales"].sum() * 100
    hm = high_disc["profit"].sum() / high_disc["sales"].sum() * 100
    discount_text = (
        f"Orders with discounts of 20% or more earn a **{hm:.1f}%** margin "
        f"versus **{lm:.1f}%** for lighter discounts."
    )
else:
    discount_text = "There is not enough discount variety in this selection to compare margins."

st.success(
    f"💡 **Automated insight:** **{top_cat['category']}** is the top category with "
    f"**${top_cat['sales']:,.0f}** in sales. The **{best_region}** region delivers the most profit. "
    f"The weakest sub-category by margin is **{worst_sub}** ({sub.loc[worst_sub, 'margin']:.1f}%). "
    f"{discount_text}"
)

# ---------------------------------------------------------------------------
# Filtered CSV download + data preview
# ---------------------------------------------------------------------------
st.download_button(
    "⬇️ Download filtered data (CSV)",
    data=filtered.drop(columns=["margin_pct"]).to_csv(index=False).encode("utf-8"),
    file_name="filtered_retail_sales.csv",
    mime="text/csv",
)

with st.expander("Preview filtered data"):
    st.dataframe(filtered.head(100), use_container_width=True)