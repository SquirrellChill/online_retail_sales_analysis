
import streamlit as st
import pandas as pd
import plotly.express as px

from utils.data_loader import (
    load_daily_sales,
    load_weekly_sales,
    load_monthly_sales
)

# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Sales Trends Analysis",
    #page_icon=" ",
    layout="wide"
)

st.title("Sales Trends Analysis")

st.markdown(
    """
    Analyze revenue performance over time using daily, weekly,
    and monthly sales data.
    """
)

st.divider()


# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

@st.cache_data
def get_sales_data():
    return {
        "Daily": load_daily_sales(),
        "Weekly": load_weekly_sales(),
        "Monthly": load_monthly_sales()
    }


sales_data = get_sales_data()


# --------------------------------------------------
# 3. SELECT ANALYSIS PERIOD
# --------------------------------------------------

col1, col2 = st.columns([1, 2])

with col1:
    period = st.selectbox(
        "Analysis Period",
        ["Daily", "Weekly", "Monthly"]
    )

df = sales_data[period].copy()


# --------------------------------------------------
# 4. PREPARE DATE COLUMN
# --------------------------------------------------

if period == "Daily":
    date_column = "Date"
    df[date_column] = pd.to_datetime(df[date_column])

elif period == "Weekly":
    date_column = "Week_Ending"
    df[date_column] = pd.to_datetime(df[date_column])

else:
    date_column = "YearMonth"
    df["_Period_Date"] = pd.to_datetime(
        df[date_column],
        format="%b %Y"
    )
    date_column = "_Period_Date"

df = df.sort_values(date_column).reset_index(drop=True)


# --------------------------------------------------
# 5. DATE FILTER
# --------------------------------------------------

min_date = df[date_column].min().date()
max_date = df[date_column].max().date()

with col2:
    selected_dates = st.date_input(
        "Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

if len(selected_dates) == 2:
    start_date, end_date = selected_dates

    df = df[
        (df[date_column].dt.date >= start_date) &
        (df[date_column].dt.date <= end_date)
    ].copy()

if df.empty:
    st.warning("No sales records found for the selected date range.")
    st.stop()


st.divider()


# --------------------------------------------------
# 6. KPI METRICS
# --------------------------------------------------

st.subheader(f"{period} Sales Overview")

total_revenue = df["Revenue"].sum()

if period in ["Daily", "Weekly"]:

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Revenue",
        f"£{total_revenue:,.2f}"
    )

    col2.metric(
        "Total Orders",
        f"{df['Orders'].sum():,.0f}"
    )

    col3.metric(
        "Total Units Sold",
        f"{df['Units'].sum():,.0f}"
    )

    col4.metric(
        "Customer Records",
        f"{df['Customers'].sum():,.0f}"
    )

else:

    highest_month = df.loc[df["Revenue"].idxmax()]
    lowest_month = df.loc[df["Revenue"].idxmin()]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Revenue",
        f"£{total_revenue:,.2f}"
    )

    col2.metric(
        "Average Monthly Revenue",
        f"£{df['Revenue'].mean():,.2f}"
    )

    col3.metric(
        "Highest Revenue Month",
        highest_month["YearMonth"],
        f"£{highest_month['Revenue']:,.2f}"
    )

    col4.metric(
        "Lowest Revenue Month",
        lowest_month["YearMonth"],
        f"£{lowest_month['Revenue']:,.2f}"
    )


# --------------------------------------------------
# 7. REVENUE TREND CHART
# --------------------------------------------------

st.divider()

st.subheader("Revenue Trend")

fig_revenue = px.line(
    df,
    x=date_column,
    y="Revenue",
    markers=True,
    title=f"{period} Revenue Over Time",
    labels={
        date_column: period,
        "Revenue": "Revenue (£)"
    }
)

fig_revenue.update_traces(
    line=dict(width=2.5),
    hovertemplate=(
        "%{x|%d %b %Y}<br>"
        "Revenue: £%{y:,.2f}"
        "<extra></extra>"
    )
)

fig_revenue.update_layout(
    template="plotly_white",
    hovermode="x unified",
    height=420,
    margin=dict(l=20, r=20, t=60, b=20),
    yaxis_tickprefix="£",
    yaxis_tickformat=",.0f"
)

st.plotly_chart(
    fig_revenue,
    use_container_width=True
)


# --------------------------------------------------
# 8. REVENUE CHANGE AND GROWTH
# --------------------------------------------------

st.divider()

st.subheader("Revenue Increases and Decreases")

if period == "Monthly":
    change_column = "Revenue_Change_%"
    change_title = "Monthly Revenue Change (%)"
else:
    change_column = "Revenue_Growth_%"
    change_title = f"{period} Revenue Growth (%)"

change_df = df.dropna(subset=[change_column]).copy()

if not change_df.empty:

    fig_change = px.bar(
        change_df,
        x=date_column,
        y=change_column,
        title=change_title,
        labels={
            date_column: period,
            change_column: "Revenue Change (%)"
        }
    )

    fig_change.update_traces(
        hovertemplate=(
            "%{x|%d %b %Y}<br>"
            "Change: %{y:.2f}%"
            "<extra></extra>"
        )
    )

    fig_change.update_layout(
        template="plotly_white",
        height=380,
        hovermode="x unified",
        margin=dict(l=20, r=20, t=60, b=20),
        yaxis_ticksuffix="%"
    )

    fig_change.add_hline(
        y=0,
        line_dash="dash",
        line_color="gray"
    )

    st.plotly_chart(
        fig_change,
        use_container_width=True
    )

else:
    st.info("No revenue change data is available for this date range.")


# --------------------------------------------------
# 9. DAILY 7-DAY MOVING AVERAGE
# --------------------------------------------------

if period == "Daily":

    st.divider()

    st.subheader("7-Day Moving Average")

    moving_df = df.dropna(
        subset=["Moving_Average_7D"]
    ).copy()

    if not moving_df.empty:

        fig_average = px.line(
            moving_df,
            x="Date",
            y="Moving_Average_7D",
            markers=False,
            title="Daily Revenue with 7-Day Moving Average",
            labels={
                "Date": "Date",
                "Moving_Average_7D": "Average Revenue (£)"
            }
        )

        fig_average.update_layout(
            template="plotly_white",
            height=380,
            hovermode="x unified",
            yaxis_tickprefix="£"
        )

        st.plotly_chart(
            fig_average,
            use_container_width=True
        )

    else:
        st.info(
            "Not enough daily records are available "
            "to calculate the 7-day moving average."
        )


# --------------------------------------------------
# 10. MONTHLY HIGHEST AND LOWEST REVENUE
# --------------------------------------------------

if period == "Monthly":

    st.divider()

    st.subheader("Monthly Revenue Performance")

    highest_month = df.loc[df["Revenue"].idxmax()]
    lowest_month = df.loc[df["Revenue"].idxmin()]

    col1, col2 = st.columns(2)

    with col1:
        st.success(
            f"Highest Revenue: {highest_month['YearMonth']} "
            f"(£{highest_month['Revenue']:,.2f})"
        )

    with col2:
        st.warning(
            f"Lowest Revenue: {lowest_month['YearMonth']} "
            f"(£{lowest_month['Revenue']:,.2f})"
        )


# --------------------------------------------------
# 11. DETAILED SALES DATA
# --------------------------------------------------

st.divider()

st.subheader("Detailed Sales Data")

display_df = df.copy()

if period == "Monthly":
    display_df = display_df.drop(
        columns=["_Period_Date"],
        errors="ignore"
    )

st.dataframe(
    display_df,
    use_container_width=True,
    hide_index=True
)

st.caption(
    f"Showing {len(df):,} {period.lower()} records "
    f"from {start_date} to {end_date}."
)
