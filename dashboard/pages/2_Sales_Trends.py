import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from utils.data_loader import load_daily_sales

# Same colors as the notebook: each color keeps one meaning
REVENUE, REVENUE_LIGHT, REVENUE_DARK = "#2a78d6", "#9ec5f4", "#104281"
INCREASE, DECREASE = "#2a78d6", "#e34948"
ORDERS, UNITS, OUTLIER, MUTED = "#eb6834", "#1baf7a", "#4a3aa7", "#6b6a65"

st.set_page_config(page_title="Sales Trends Analysis", layout="wide")


@st.cache_data
def get_daily():
    df = load_daily_sales()
    df["Date"] = pd.to_datetime(df["Date"])
    return df.sort_values("Date").set_index("Date")


def show(fig, title, money=True, height=400, note=None):
    """One style for every chart. The note appears only for the full date range."""
    fig.update_layout(
        template="plotly_white", height=height, hovermode="x unified",
        title=dict(text=f"<b>{title}</b>", x=0),
        margin=dict(l=10, r=10, t=60, b=10),
        legend=dict(orientation="h", y=1.02, x=1, xanchor="right", yanchor="bottom"),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#e6e5df")
    if money:
        fig.update_yaxes(tickprefix="£", tickformat="~s", hoverformat=",.0f")
    st.plotly_chart(fig, use_container_width=True, theme=None)
    if note and full_range:
        st.caption(note)


def line(x, y, name, color, **kw):
    kw.setdefault("mode", "lines")
    return go.Scatter(x=x, y=y, name=name, line=dict(color=color, width=2), **kw)


def bar(x, y, name="", color=REVENUE, **kw):
    return go.Bar(x=x, y=y, name=name, marker_color=color, **kw)


def up_down(values):
    return [MUTED if pd.isna(v) else INCREASE if v >= 0 else DECREASE for v in values]


# ---------- Data and filter ----------
all_daily = get_daily()
first, last = all_daily.index.min().date(), all_daily.index.max().date()

st.title("Sales Trends Analysis")
dates = st.sidebar.date_input("Date range", (first, last), first, last)
if len(dates) != 2:
    st.info("Choose an end date to continue.")
    st.stop()
start, end = dates
full_range = (start, end) == (first, last)
daily = all_daily.loc[str(start):str(end)].copy()
if daily.empty:
    st.warning("No sales in this date range. Choose a wider range.")
    st.stop()

# Weekly and monthly tables come from daily, so all views follow one filter
totals = {"Revenue": "sum", "Orders": "sum", "Units": "sum"}
weekly = daily.resample("W-SUN").agg(totals)
monthly = daily.resample("MS").agg(totals)
monthly["Average"] = daily["Revenue"].resample("MS").mean()
monthly["Std"] = daily["Revenue"].resample("MS").std()

# A month is incomplete if the selected data does not cover all of it
month_end = monthly.index + pd.offsets.MonthEnd(0)
partial = (month_end > pd.Timestamp(end)) | (monthly.index < pd.Timestamp(start))
labels = [f"{d:%b %Y}" + ("*" if p else "") for d, p in zip(monthly.index, partial)]

# ---------- KPIs ----------
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total revenue", f"£{daily['Revenue'].sum():,.0f}")
k2.metric("Total orders", f"{daily['Orders'].sum():,.0f}")
k3.metric("Units sold", f"{daily['Units'].sum():,.0f}")
k4.metric("Average daily revenue", f"£{daily['Revenue'].mean():,.0f}")

tab_day, tab_week, tab_month, tab_find, tab_data = st.tabs(
    ["Daily", "Weekly", "Monthly", "Findings", "Data"]
)

# ---------- Daily ----------
with tab_day:
    peak = daily["Revenue"].idxmax()
    fig = go.Figure(line(daily.index, daily["Revenue"], "Revenue", REVENUE))
    fig.add_annotation(x=peak, y=daily.loc[peak, "Revenue"],
                       text=f"{peak:%d %b %Y}: £{daily.loc[peak, 'Revenue']:,.0f}")
    show(fig, "Daily revenue trend",
         note="Daily revenue changes sharply. The level is higher from September 2011.")

    growth = daily["Revenue"].pct_change() * 100
    fig = go.Figure(bar(daily.index, growth, "Change", up_down(growth)))
    fig.update_yaxes(ticksuffix="%")
    show(fig, "Daily growth (blue) and decline (red)", money=False,
         note="Increases and decreases are almost equally common.")

    fig = go.Figure([
        line(daily.index, daily["Revenue"], "Daily revenue", REVENUE_LIGHT),
        line(daily.index, daily["Revenue"].rolling(7).mean(), "7-day average", REVENUE_DARK),
    ])
    show(fig, "Daily revenue with 7-day moving average",
         note="The average removes noise: stable until August, then rising.")

    left, right = st.columns(2)
    with left:
        order = ["Monday", "Tuesday", "Wednesday", "Thursday",
                 "Friday", "Saturday", "Sunday"]
        week_avg = daily.groupby(daily.index.day_name())["Revenue"].mean().reindex(order)
        text = ["No sales" if pd.isna(v) else f"£{v / 1000:.1f}k" for v in week_avg]
        fig = go.Figure(bar(order, week_avg.fillna(0), "Average",
                            text=text, textposition="outside"))
        show(fig, "Average revenue by weekday",
             note="Tuesday and Thursday are strongest. Sunday is weakest.")
    with right:
        # IQR limits use the full dataset, so they do not move with the filter
        q1, q3 = all_daily["Revenue"].quantile([0.25, 0.75])
        upper, lower = q3 + 1.5 * (q3 - q1), q1 - 1.5 * (q3 - q1)
        odd = daily[(daily["Revenue"] > upper) | (daily["Revenue"] < lower)]
        fig = go.Figure([
            line(daily.index, daily["Revenue"], "Revenue", REVENUE),
            go.Scatter(x=odd.index, y=odd["Revenue"], mode="markers",
                       name="Potential outlier", marker=dict(color=OUTLIER, size=9)),
        ])
        fig.add_hline(y=upper, line_dash="dash", line_color=MUTED)
        show(fig, "Potential outliers (IQR)",
             note="Nine days are above the upper limit. Check them before concluding.")

# ---------- Weekly ----------
with tab_week:
    fig = go.Figure(line(weekly.index, weekly["Revenue"], "Revenue",
                         REVENUE, mode="lines+markers"))
    show(fig, "Weekly revenue trend (week ending Sunday)")
    change = (weekly["Revenue"].pct_change() * 100).replace([np.inf, -np.inf], np.nan)
    fig = go.Figure(bar(weekly.index, change, "Change", up_down(change)))
    fig.update_yaxes(ticksuffix="%")
    show(fig, "Weekly growth (blue) and decline (red)", money=False)
    st.caption("The first and last weeks in the selection may be incomplete.")

# ---------- Monthly ----------
with tab_month:
    complete = monthly[~partial]
    if not complete.empty:
        hi, lo = complete["Revenue"].idxmax(), complete["Revenue"].idxmin()
        a, b = st.columns(2)
        a.success(f"Highest complete month: {hi:%b %Y} (£{complete.loc[hi, 'Revenue']:,.0f})")
        b.warning(f"Lowest complete month: {lo:%b %Y} (£{complete.loc[lo, 'Revenue']:,.0f})")

    left, right = st.columns(2)
    with left:
        show(go.Figure(line(labels, monthly["Revenue"], "Revenue",
                            REVENUE, mode="lines+markers")), "Monthly revenue trend")
        show(go.Figure(bar(labels, monthly["Average"], "Average")),
             "Average daily revenue by month",
             note="This compares months fairly, even with different numbers of days.")
    with right:
        diff = monthly["Revenue"].diff()
        show(go.Figure(bar(labels, diff, "Change", up_down(diff))),
             "Monthly revenue change")
        show(go.Figure(bar(labels, monthly["Std"], "Std. deviation")),
             "Daily revenue volatility by month",
             note="Higher standard deviation means sales varied more.")

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                        subplot_titles=("Orders", "Units sold"))
    for row, (col, color) in enumerate([("Orders", ORDERS), ("Units", UNITS)], 1):
        fig.add_trace(line(labels, monthly[col], col, color,
                           mode="lines+markers"), row=row, col=1)
    fig.update_yaxes(rangemode="tozero")
    show(fig, "Monthly orders and units sold", money=False, height=520)

    fig = go.Figure([
        bar(labels, monthly[c] / monthly[c].iloc[0] * 100, c, color)
        for c, color in [("Orders", ORDERS), ("Units", UNITS)]
    ])
    fig.add_hline(y=100, line_dash="dash", line_color=MUTED)
    show(fig, "Orders vs units (first month = 100)", money=False)
    st.caption("* Incomplete month in the selected data.")

# ---------- Findings (full period) ----------
with tab_find:
    st.caption("These findings describe the full period, not the selected dates.")
    st.markdown("""
- **November 2011** had the highest revenue (£1,503,867); **February 2011** the lowest (£522,546).
- **Tuesday and Thursday** are the strongest days. No sales were recorded on Saturdays.
- The highest day was **9 December 2011** (£200,901).

**Actions**
1. Prepare stock and staff from September (more years of data are needed to confirm the season).
2. Consider Sunday promotions.
3. Check unusually large orders, cancellations and returns.
4. Do not compare December 1–9 directly with complete months.
""")

# ---------- Data ----------
with tab_data:
    st.dataframe(daily.reset_index(), use_container_width=True, hide_index=True)