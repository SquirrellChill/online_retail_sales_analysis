import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from utils.data_loader import load_sales_data
from utils.charts import create_bar_chart

st.set_page_config(page_title="Country Analysis", layout="wide")

st.title("Country Sales Analysis")
st.markdown(
    "**Question:** which countries and geographical groups bring in the most revenue, "
    "and how much does the business depend on the United Kingdom?"
)

# ---------------------------------------------------------------
# 1. Load data (made by notebooks/country_analysis.ipynb)
# ---------------------------------------------------------------
df = load_sales_data("country_sales_analysis.csv")

# Geographical groups (the CSV has no region column, so we add it here)
REGION_MAP = {
    "United Kingdom": "United Kingdom",
    "Germany": "Europe (excl. UK)", "France": "Europe (excl. UK)", "EIRE": "Europe (excl. UK)",
    "Spain": "Europe (excl. UK)", "Netherlands": "Europe (excl. UK)", "Belgium": "Europe (excl. UK)",
    "Switzerland": "Europe (excl. UK)", "Portugal": "Europe (excl. UK)", "Norway": "Europe (excl. UK)",
    "Italy": "Europe (excl. UK)", "Sweden": "Europe (excl. UK)", "Finland": "Europe (excl. UK)",
    "Channel Islands": "Europe (excl. UK)", "Denmark": "Europe (excl. UK)", "Cyprus": "Europe (excl. UK)",
    "Austria": "Europe (excl. UK)", "Poland": "Europe (excl. UK)", "Greece": "Europe (excl. UK)",
    "Iceland": "Europe (excl. UK)", "Malta": "Europe (excl. UK)", "Lithuania": "Europe (excl. UK)",
    "Czech Republic": "Europe (excl. UK)", "European Community": "Europe (excl. UK)",
    "Australia": "Asia-Pacific", "Japan": "Asia-Pacific", "Singapore": "Asia-Pacific", "Hong Kong": "Asia-Pacific",
    "Israel": "Middle East", "United Arab Emirates": "Middle East", "Lebanon": "Middle East",
    "Bahrain": "Middle East", "Saudi Arabia": "Middle East",
    "Canada": "Americas", "USA": "Americas", "Brazil": "Americas",
    "RSA": "Africa",
    "Unspecified": "Unspecified",
}
df["Region"] = df["Country"].map(REGION_MAP).fillna("Other")

# ---------------------------------------------------------------
# 2. Controls
# ---------------------------------------------------------------
st.sidebar.header("Country filters")
exclude_uk = st.sidebar.checkbox("Exclude United Kingdom", value=False)
top_n = st.sidebar.slider("Number of countries in ranking", 5, 20, 10)

view = df[df["Country"] != "United Kingdom"] if exclude_uk else df
view = view.sort_values("Revenue", ascending=False).copy()
view["Rank"] = range(1, len(view) + 1)  # rank inside the current view

# ---------------------------------------------------------------
# 3. KPI cards (share is always % of total revenue of all countries)
# ---------------------------------------------------------------
top = view.iloc[0]
uk_share = df.loc[df["Country"] == "United Kingdom", "Share_%"].iloc[0]

c1, c2, c3, c4 = st.columns([1, 0.8, 1, 1.4])
c1.metric("Total revenue", f"£{df['Revenue'].sum() / 1e6:.2f}M")
n_countries = df[~df["Country"].isin(["Unspecified", "European Community"])]["Country"].nunique()
c2.metric("Countries", f"{n_countries}")
c2.caption("Excludes 'Unspecified' and 'European Community'")
c3.metric("UK share", f"{uk_share:.1f}%")
c4.metric("Top country shown", top["Country"])
c4.caption(f"{top['Share_%']:.1f}% of total revenue")

st.divider()

# ---------------------------------------------------------------
# 4. Ranking + map
# ---------------------------------------------------------------
left, right = st.columns(2)

with left:
    ranking = view.head(top_n)
    fig = create_bar_chart(
        ranking, x="Country", y="Revenue",
        title=f"Top {top_n} countries by revenue" + (" (excluding UK)" if exclude_uk else ""),
        y_label="Revenue (GBP)",
    )
    st.plotly_chart(fig)
    st.caption("The UK is so large that the other bars look small. Tick 'Exclude United Kingdom' in the sidebar to compare the other countries.")

with right:
    map_df = view[~view["Country"].isin(["Unspecified", "European Community", "Channel Islands"])].copy()
    map_df["Country_Map"] = map_df["Country"].replace(
        {"EIRE": "Ireland", "USA": "United States", "RSA": "South Africa"}
    )
    map_df["Log_Revenue"] = np.log10(map_df["Revenue"])
    fig_map = px.choropleth(
        map_df, locations="Country_Map", locationmode="country names",
        color="Log_Revenue", hover_name="Country",
        hover_data={"Revenue": ":,.0f", "Orders": True, "Customers": True,
                    "Country_Map": False, "Log_Revenue": False},
        color_continuous_scale="Blues",
        title="Revenue by country (log colour scale)",
    )
    fig_map.update_coloraxes(colorbar=dict(
        title="Revenue", tickvals=[3, 4, 5, 6, 7],
        ticktext=["1K", "10K", "100K", "1M", "10M"],
    ))
    fig_map.update_layout(template="plotly_white", height=450, margin=dict(l=0, r=0, t=40, b=0))
    st.plotly_chart(fig_map)
    st.caption("Unspecified, European Community and Channel Islands cannot be placed on the map.")

# ---------------------------------------------------------------
# 5. Orders vs revenue + average order value
# ---------------------------------------------------------------
left, right = st.columns(2)

with left:
    fig_sc = px.scatter(
        view, x="Orders", y="Revenue", color="Region", hover_name="Country",
        log_x=True, log_y=True,
        title="Orders vs revenue (log scale)",
        labels={"Revenue": "Revenue (GBP)"},
    )
    fig_sc.update_traces(marker=dict(size=11))
    fig_sc.update_layout(template="plotly_white")
    st.plotly_chart(fig_sc)

with right:
    aov = view[view["Orders"] >= 10].sort_values("AOV", ascending=False).head(10)
    fig_aov = create_bar_chart(
        aov, x="Country", y="AOV",
        title="Average order value (countries with 10+ orders)",
        y_label="Average order value (GBP)",
    )
    st.plotly_chart(fig_aov)
    st.caption("High average order values come from a few large buyers (for example the Netherlands "
               "and Australia have only 9 customers each), not from every customer spending more.")

# ---------------------------------------------------------------
# 5b. How much does the business depend on the UK?
# ---------------------------------------------------------------
st.subheader("Dependence on the United Kingdom")
is_uk = df["Country"] == "United Kingdom"
dep = pd.DataFrame({
    "Measure": ["Revenue", "Orders", "Customers"],
    "United Kingdom": [df.loc[is_uk, c].sum() / df[c].sum() * 100 for c in ["Revenue", "Orders", "Customers"]],
})
dep["Rest of the world"] = 100 - dep["United Kingdom"]
dep_long = dep.melt(id_vars="Measure", var_name="Market", value_name="Share (%)")
fig_dep = px.bar(
    dep_long, x="Share (%)", y="Measure", color="Market", orientation="h", text_auto=".1f",
    title="UK vs rest of the world (share of total)",
    color_discrete_map={"United Kingdom": "#1f4e79", "Rest of the world": "#9ecae1"},
)
fig_dep.update_layout(template="plotly_white", barmode="stack", yaxis_title=None, height=300)
st.plotly_chart(fig_dep)
st.caption(
    f"The UK gives {dep.loc[0, 'United Kingdom']:.1f}% of revenue, {dep.loc[1, 'United Kingdom']:.1f}% of orders "
    f"and {dep.loc[2, 'United Kingdom']:.1f}% of customers. Customers only counts orders that have a CustomerID."
)

# ---------------------------------------------------------------
# 6. Geographical groups
# ---------------------------------------------------------------
region = (
    view.groupby("Region", as_index=False)
    .agg(Revenue=("Revenue", "sum"))
    .sort_values("Revenue", ascending=False)
)
fig_reg = create_bar_chart(
    region, x="Region", y="Revenue",
    title="Revenue by geographical group",
    y_label="Revenue (GBP)",
)
st.plotly_chart(fig_reg)

# ---------------------------------------------------------------
# 7. Detail table
# ---------------------------------------------------------------
st.subheader("Country table")
st.dataframe(
    view[["Rank", "Country", "Region", "Revenue", "Orders", "Customers", "Quantity", "AOV", "Share_%"]],
    hide_index=True,
    column_config={
        "Revenue": st.column_config.NumberColumn("Revenue (GBP)", format="£%.0f"),
        "AOV": st.column_config.NumberColumn("Avg order value", format="£%.0f"),
        "Share_%": st.column_config.NumberColumn("Share of revenue (%)", format="%.2f"),
    },
)