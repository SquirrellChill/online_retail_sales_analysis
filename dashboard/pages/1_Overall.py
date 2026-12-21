import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.data_loader import load_daily_sales, load_sales_data

# Same colours as the Sales Trends page: each colour keeps one meaning
REVENUE, REVENUE_LIGHT, REVENUE_DARK = "#2a78d6", "#9ec5f4", "#104281"
ORDERS, UNITS, OUTLIER, MUTED = "#eb6834", "#1baf7a", "#4a3aa7", "#6b6a65"
DECREASE = "#e34948"

st.set_page_config(page_title="Overall Performance", layout="wide")


# ---------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------
def money(x):
    """9001744 -> £9.00M, 285446 -> £285K"""
    if abs(x) >= 1e6:
        return f"£{x / 1e6:,.2f}M"
    if abs(x) >= 1e3:
        return f"£{x / 1e3:,.0f}K"
    return f"£{x:,.0f}"


def show(fig, title, money_axis=True, height=380, horizontal=False):
    """One style for every chart on this page."""
    fig.update_layout(
        template="plotly_white", height=height,
        title=dict(text=f"<b>{title}</b>", x=0),
        margin=dict(l=10, r=10, t=60, b=10),
        legend=dict(orientation="h", y=1.02, x=1, xanchor="right", yanchor="bottom"),
    )
    value_axis = fig.update_xaxes if horizontal else fig.update_yaxes
    other_axis = fig.update_yaxes if horizontal else fig.update_xaxes
    other_axis(showgrid=False)
    value_axis(gridcolor="#e6e5df")
    if money_axis:
        value_axis(tickprefix="£", tickformat="~s", hoverformat=",.0f")
    st.plotly_chart(fig, use_container_width=True, theme=None)


# ---------------------------------------------------------------
# 1. Load data (made by the notebooks, see data/processed/powerbi)
# ---------------------------------------------------------------
@st.cache_data
def get_daily():
    df = load_daily_sales()
    df["Date"] = pd.to_datetime(df["Date"])
    return df.sort_values("Date").set_index("Date")


daily = get_daily()
countries = load_sales_data("country_sales_analysis.csv")
products = load_sales_data("product_performance_summary.csv")

for col in ["Net_Revenue", "Net_Units", "Returned_Value"]:
    if col in products.columns:
        products[col] = pd.to_numeric(products[col], errors="coerce").fillna(0)

# ---------------------------------------------------------------
# 2. Title
# ---------------------------------------------------------------
first, last = daily.index.min(), daily.index.max()

st.title("Overall Performance")
st.markdown(
    "**Question:** how did the business perform over the whole period, and where "
    "does the revenue come from (time, countries and products)?"
)
st.caption(
    f"UCI Online Retail data, {first:%d %b %Y} to {last:%d %b %Y}. "
    "Cleaned sales only (cancellations and returns removed, except where noted)."
)

# ---------------------------------------------------------------
# 3. KPI cards
# ---------------------------------------------------------------
total_revenue = daily["Revenue"].sum()
total_orders = daily["Orders"].sum()
total_units = daily["Units"].sum()
aov = total_revenue / total_orders
n_countries = countries[~countries["Country"].isin(["Unspecified", "European Community"])]["Country"].nunique()
uk_share = countries.loc[countries["Country"] == "United Kingdom", "Share_%"].sum()

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Total revenue", money(total_revenue))
k2.metric("Total orders", f"{total_orders:,.0f}")
k3.metric("Units sold", f"{total_units:,.0f}")
k4.metric("Average order value", f"£{aov:,.0f}")
k5.metric("Countries", f"{n_countries}")
k6.metric("UK share of revenue", f"{uk_share:.1f}%")

st.divider()

# ---------------------------------------------------------------
# 4. Revenue over time
# ---------------------------------------------------------------
st.subheader("1. Revenue over time")

totals = {"Revenue": "sum", "Orders": "sum", "Units": "sum"}
monthly = daily.resample("MS").agg(totals)
monthly["Average"] = daily["Revenue"].resample("MS").mean()

# A month is incomplete if the data does not cover all of it
partial = (monthly.index + pd.offsets.MonthEnd(0)) > last
labels = [f"{d:%b %Y}" + ("*" if p else "") for d, p in zip(monthly.index, partial)]
bar_colors = [REVENUE_LIGHT if p else REVENUE for p in partial]

left, right = st.columns(2)
with left:
    fig = go.Figure(go.Bar(x=labels, y=monthly["Revenue"], marker_color=bar_colors, name="Revenue"))
    show(fig, "Monthly revenue")
with right:
    fig = go.Figure(go.Scatter(
        x=labels, y=monthly["Average"], mode="lines+markers", name="Average daily revenue",
        line=dict(color=REVENUE_DARK, width=2),
    ))
    fig.update_yaxes(rangemode="tozero")
    show(fig, "Average daily revenue by month")
st.caption(
    "* Light bar = incomplete month (the data stops on "
    f"{last:%d %b %Y}). Average daily revenue compares months fairly."
)

# ---------------------------------------------------------------
# 5. Countries
# ---------------------------------------------------------------
st.subheader("2. Where the revenue comes from: countries")

by_country = countries.sort_values("Revenue", ascending=False)
others = by_country[by_country["Country"] != "United Kingdom"]

left, right = st.columns(2)
with left:
    top = others.head(10).iloc[::-1]  # reversed so the biggest bar is on top
    fig = go.Figure(go.Bar(
        x=top["Revenue"], y=top["Country"], orientation="h",
        marker_color=REVENUE, name="Revenue",
        text=[money(v) for v in top["Revenue"]], textposition="outside",
    ))
    fig.update_xaxes(range=[0, top["Revenue"].max() * 1.2])
    show(fig, "Top 10 countries outside the UK", horizontal=True)
with right:
    uk_rev = by_country.loc[by_country["Country"] == "United Kingdom", "Revenue"].sum()
    fig = go.Figure(go.Pie(
        labels=["United Kingdom", "All other countries"],
        values=[uk_rev, others["Revenue"].sum()],
        hole=0.55, sort=False, textinfo="percent",
        marker=dict(colors=[REVENUE, ORDERS]),
    ))
    show(fig, "Revenue: UK vs the rest", money_axis=False)

# ---------------------------------------------------------------
# 6. Products
# ---------------------------------------------------------------
st.subheader("3. What sells: products")
st.caption("Product figures cover catalog products only (fees and postage codes are excluded) and are net of returns.")

earners = products[products["Net_Revenue"] > 0].sort_values("Net_Revenue", ascending=False)
cum_pct = earners["Net_Revenue"].cumsum() / earners["Net_Revenue"].sum() * 100
n_80 = int((cum_pct < 80).sum() + 1)
pct_80 = n_80 / len(earners) * 100

p1, p2, p3 = st.columns(3)
p1.metric("Products with sales", f"{len(earners):,}")
p2.metric("Products making 80% of revenue", f"{n_80:,}")
p2.caption(f"{pct_80:.0f}% of the products that earn revenue")
if "Returned_Value" in products.columns:
    gross = products["Net_Revenue"].sum() + products["Returned_Value"].sum()
    p3.metric("Value returned", money(products["Returned_Value"].sum()))
    p3.caption(f"{products['Returned_Value'].sum() / gross * 100:.1f}% of product sales")

left, right = st.columns(2)
with left:
    label_col = "Label" if "Label" in products.columns else "Description"
    top = earners.head(10).iloc[::-1]
    names = top[label_col].astype(str).str.replace("\n", " ", regex=False).str.slice(0, 40)
    fig = go.Figure(go.Bar(
        x=top["Net_Revenue"], y=names, orientation="h",
        marker_color=REVENUE, name="Net revenue",
        text=[money(v) for v in top["Net_Revenue"]], textposition="outside",
    ))
    fig.update_xaxes(range=[0, top["Net_Revenue"].max() * 1.25])
    show(fig, "Top 10 products by net revenue", horizontal=True, height=420)
with right:
    x = np.arange(1, len(earners) + 1) / len(earners) * 100
    fig = go.Figure([
        go.Scatter(x=np.r_[0, x], y=np.r_[0, cum_pct], mode="lines", name="Cumulative revenue",
                   line=dict(color=REVENUE, width=3), fill="tozeroy", fillcolor="rgba(42,120,214,0.12)"),
        go.Scatter(x=[0, 100], y=[0, 100], mode="lines", name="Equal share",
                   line=dict(color=MUTED, width=1.5, dash="dash")),
    ])
    fig.add_hline(y=80, line_dash="dot", line_color=ORDERS)
    fig.update_xaxes(ticksuffix="%", title="Share of products (best first)")
    fig.update_yaxes(ticksuffix="%", title="Share of net revenue")
    show(fig, "Revenue concentration (80/20 view)", money_axis=False, height=420)

# ---------------------------------------------------------------
# 7. Key findings (calculated from the data, so they stay correct)
# ---------------------------------------------------------------
st.divider()
st.subheader("Key findings")

complete = monthly[~partial]
hi, lo = complete["Revenue"].idxmax(), complete["Revenue"].idxmin()
peak_day = daily["Revenue"].idxmax()
top_country = others.iloc[0]

st.markdown(f"""
- **Revenue:** {money(total_revenue)} from {total_orders:,.0f} orders, an average of **£{aov:,.0f} per order**.
- **Seasonality:** {hi:%B %Y} was the strongest complete month ({money(complete.loc[hi, 'Revenue'])}); {lo:%B %Y} was the weakest ({money(complete.loc[lo, 'Revenue'])}). The best single day was {peak_day:%d %b %Y} ({money(daily.loc[peak_day, 'Revenue'])}).
- **Country dependence:** the UK gives **{uk_share:.1f}%** of revenue. The biggest market outside the UK is {top_country['Country']} ({top_country['Share_%']:.1f}%).
- **Product concentration:** **{n_80:,} products ({pct_80:.0f}%)** generate 80% of net product revenue.
""")

# ---------------------------------------------------------------
# 8. Go deeper
# ---------------------------------------------------------------
st.info("Open a section in the sidebar for the detail behind each number.")
try:
    c1, c2, c3 = st.columns(3)
    c1.page_link("pages/2_Sales_Trends.py", label="Sales Trends", icon="📈")
    c2.page_link("pages/3_Country_Analysis.py", label="Country Analysis", icon="🌍")
    c3.page_link("pages/4_Product_Performance.py", label="Product Performance", icon="📦")
except Exception:
    pass  # links are only a shortcut; the sidebar always works