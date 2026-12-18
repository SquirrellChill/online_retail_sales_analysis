from pathlib import Path

import numpy as np

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Product Performance",
    page_icon="📦",
    layout="wide"
)

# =========================================================
# CUSTOM STYLING
# =========================================================

st.markdown("""
<style>
/* KPI cards */
.kpi-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 16px 14px;
    min-height: 112px;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
    border-left: 5px solid var(--kpi-color);
}

.kpi-label {
    color: #64748B;
    font-size: 13px;
    font-weight: 600;
    margin-bottom: 10px;
}

.kpi-value {
    color: #1E293B;
    font-size: 24px;
    font-weight: 750;
    line-height: 1.3;
    white-space: nowrap;
}

.kpi-description {
    color: #94A3B8;
    font-size: 11px;
    margin-top: 5px;
}

/* Chart containers */
div[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 12px;
}

/* Chart background */
div[data-testid="stPlotlyChart"] {
    border-radius: 10px;
}

/* Section headings */
h3 {
    color: #1E293B;
}
</style>
""", unsafe_allow_html=True)


st.title("📦 Product Performance")

st.caption(
    "Product portfolio, revenue contribution, return patterns, "
    "and operational review."
)


# =========================================================
# 1. LOAD DATA
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

POWERBI_DIR = PROJECT_ROOT / "data" / "processed" / "powerbi"


@st.cache_data
def load_csv(filename):
    path = POWERBI_DIR / filename

    if not path.exists():
        st.error(f"Required data file not found: {path}")
        st.stop()

    return pd.read_csv(path)


def _first_existing_column(data, candidates):
    """Return the first candidate column present in a dataframe."""
    return next((column for column in candidates if column in data.columns), None)


def show_chart_detail(event, data, title, fields, point_index_adjustment=0):
    """Render an explicitly labelled detail panel for the selected chart item."""
    selected_points = getattr(getattr(event, "selection", None), "points", [])

    st.markdown(f"**{title}**")
    if not selected_points:
        st.info("Click a bar or product point above to display its detailed information here.")
        return

    point = selected_points[0]
    point_index = point.get("point_index")
    if point_index is None:
        st.warning("The selected chart item could not be matched to a data row.")
        return

    row_index = int(point_index) - point_index_adjustment
    if row_index < 0 or row_index >= len(data):
        st.info("Please select a product point or category bar, not a reference marker.")
        return

    row = data.iloc[row_index]
    detail_rows = []
    for label, source in fields:
        if callable(source):
            value = source(row, row_index, data)
        elif source is None:
            value = "Not available in the current summary CSV"
        elif isinstance(source, (tuple, list)):
            column = _first_existing_column(data, source)
            value = row[column] if column else "Not available in the current summary CSV"
        else:
            value = row[source] if source in data.columns else "Not available in the current summary CSV"

        if pd.isna(value) if not isinstance(value, (list, dict, tuple)) else False:
            value = "Not available"
        detail_rows.append({"Information": label, "Value": value})

    detail_df = pd.DataFrame(detail_rows)
    st.dataframe(detail_df, use_container_width=True, hide_index=True)


products = load_csv("product_performance_summary.csv")
large_orders = load_csv("large_orders_review.csv")
price_tiers = load_csv("price_tier_summary.csv")
order_sizes = load_csv("order_size_summary.csv")


# Convert numeric columns
numeric_columns = [
    "Net_Units",
    "Net_Revenue",
    "Typical_Price",
    "Returned_Value",
    "Return_Invoices",
    "Orders",
    "Units_Sold",
    "Units_Returned",
]

for col in numeric_columns:
    if col in products.columns:
        products[col] = pd.to_numeric(
            products[col], errors="coerce"
        ).fillna(0)


for col in ["Quantity", "Revenue", "UnitPrice"]:
    if col in large_orders.columns:
        large_orders[col] = pd.to_numeric(
            large_orders[col], errors="coerce"
        )


for col in [
    "Order_Lines",
    "Order_Lines_Pct",
    "Catalog_Products",
    "Median_Net_Units"
]:
    price_tiers[col] = pd.to_numeric(
        price_tiers[col], errors="coerce"
    ).fillna(0)


for col in [
    "Order_Lines",
    "Revenue",
    "Lines_Pct",
    "Revenue_Pct"
]:
    order_sizes[col] = pd.to_numeric(
        order_sizes[col], errors="coerce"
    ).fillna(0)


# =========================================================
# 2. PRODUCT FILTERS
# =========================================================

st.divider()
st.subheader("Product Filters")

filter_col1, filter_col2, filter_col3 = st.columns(3)


demand_column = next(
    (
        col for col in [
            "Demand_Category",
            "Demand Category",
            "DemandCategory",
            "Demand_Group"
        ]
        if col in products.columns
    ),
    None
)


with filter_col1:
    if demand_column:
        demand_options = (
            products[demand_column]
            .dropna()
            .astype(str)
            .sort_values()
            .unique()
            .tolist()
        )

        selected_demand = st.selectbox(
            "Demand Category",
            ["All"] + demand_options,
            key="demand_filter"
        )
    else:
        selected_demand = st.selectbox(
            "Demand Category",
            ["All"],
            disabled=True,
            key="demand_filter"
        )

        st.caption(
            "Demand Category is not available in the current CSV."
        )


with filter_col2:
    if "Product_Role" in products.columns:
        role_options = (
            products["Product_Role"]
            .dropna()
            .astype(str)
            .sort_values()
            .unique()
            .tolist()
        )

        selected_role = st.selectbox(
            "Product Role",
            ["All"] + role_options,
            key="role_filter"
        )
    else:
        selected_role = st.selectbox(
            "Product Role",
            ["All"],
            disabled=True,
            key="role_filter"
        )


with filter_col3:
    search_product = st.text_input(
        "Search Product",
        placeholder="Enter product name or stock code...",
        key="product_search"
    )


# Apply filters
filtered_products = products.copy()


if demand_column and selected_demand != "All":
    filtered_products = filtered_products[
        filtered_products[demand_column].astype(str)
        == selected_demand
    ]


if (
    "Product_Role" in filtered_products.columns
    and selected_role != "All"
):
    filtered_products = filtered_products[
        filtered_products["Product_Role"].astype(str)
        == selected_role
    ]


if search_product.strip():
    search_text = search_product.strip()

    description_match = (
        filtered_products["Description"]
        .fillna("")
        .astype(str)
        .str.contains(search_text, case=False, na=False)
        if "Description" in filtered_products.columns
        else pd.Series(False, index=filtered_products.index)
    )

    stock_match = (
        filtered_products["StockCode"]
        .fillna("")
        .astype(str)
        .str.contains(search_text, case=False, na=False)
        if "StockCode" in filtered_products.columns
        else pd.Series(False, index=filtered_products.index)
    )

    filtered_products = filtered_products[
        description_match | stock_match
    ]


st.caption(
    f"Showing {len(filtered_products):,} of "
    f"{len(products):,} products"
)


# =========================================================
# 3. KPI OVERVIEW
# =========================================================

st.divider()
st.subheader("Product Performance Overview")


total_net_revenue = filtered_products["Net_Revenue"].sum()

active_products = filtered_products["StockCode"].nunique()

total_order_lines = filtered_products["Orders"].sum()

median_product_price = filtered_products["Typical_Price"].median()

total_returned_value = filtered_products["Returned_Value"].sum()


kpi_data = [
    {
        "label": "Net Revenue",
        "value": f"£{total_net_revenue:,.0f}",
        "color": "#2563EB",
        "description": "Total net revenue"
    },
    {
        "label": "Active Products",
        "value": f"{active_products:,}",
        "color": "#16A34A",
        "description": "Unique products"
    },
    {
        "label": "Order Lines",
        "value": f"{total_order_lines:,.0f}",
        "color": "#F97316",
        "description": "Total product orders"
    },
    {
        "label": "Median Product Price",
        "value": f"£{median_product_price:,.2f}",
        "color": "#9333EA",
        "description": "Median typical price"
    },
    {
        "label": "Returned Value",
        "value": f"£{total_returned_value:,.0f}",
        "color": "#DC2626",
        "description": "Total returned value"
    }
]


kpi_columns = st.columns(5, gap="medium")

for col, kpi in zip(kpi_columns, kpi_data):
    with col:
        st.markdown(
            f"""
            <div class="kpi-card"
                 style="--kpi-color:{kpi['color']};">
                <div class="kpi-label">{kpi['label']}</div>
                <div class="kpi-value">{kpi['value']}</div>
                <div class="kpi-description">
                    {kpi['description']}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )


# =========================================================
# 4. PRODUCT PORTFOLIO + TOP 10 PRODUCTS
# =========================================================

st.divider()

chart_col1, chart_col2 = st.columns(2, gap="large")


# ---------------------------------------------------------
# 4.1 PRODUCT PORTFOLIO ROLES
# ---------------------------------------------------------

with chart_col1:
    with st.container(border=True):

        st.subheader("Product Portfolio Roles")

        st.caption(
            "Understand product performance based on "
            "net units kept and net revenue."
        )

        portfolio = filtered_products[
            (filtered_products["Net_Units"] > 0)
            & (filtered_products["Net_Revenue"] > 0)
        ].copy()

        if not portfolio.empty:

            role_order = (
                portfolio["Product_Role"]
                .fillna("Other")
                .value_counts()
                .index.tolist()
            )

            fig_portfolio = px.scatter(
                portfolio,
                x="Net_Units",
                y="Net_Revenue",
                color="Product_Role",
                hover_name="Description",
                hover_data={
                    "StockCode": True,
                    "Net_Units": ":,.0f",
                    "Net_Revenue": ":£,.2f",
                    "Product_Role": True,
                },
                log_x=True,
                log_y=True,
                category_orders={
                    "Product_Role": role_order
                },
                color_discrete_map={
                    "Stars": "#3498DB",
                    "Slow Movers": "#D5DEE8",
                    "Premium Items": "#A64D79",
                    "Cheap Add-Ons": "#F4B942",
                },
                labels={
                    "Net_Units": "Net Units Kept (Log Scale)",
                    "Net_Revenue": "Net Revenue (£, Log Scale)",
                    "Product_Role": "Product Role",
                },
            )

            fig_portfolio.add_vline(
                x=portfolio["Net_Units"].median(),
                line_dash="dash",
                line_color="gray",
                opacity=0.8
            )

            fig_portfolio.add_hline(
                y=portfolio["Net_Revenue"].median(),
                line_dash="dash",
                line_color="gray",
                opacity=0.8
            )

            fig_portfolio.update_layout(
                template="plotly_white",
                height=500,
                legend_title_text="",
                margin=dict(l=10, r=10, t=35, b=10)
            )

            portfolio_event = st.plotly_chart(
                fig_portfolio,
                width="stretch",
                key="portfolio_roles_chart",
                on_select="rerun",
                selection_mode="points"
            )
           

        else:
            st.info(
                "No positive net-unit and net-revenue "
                "records are available for this chart."
            )




# ---------------------------------------------------------
# 4.2 TOP 10 PRODUCTS
# ---------------------------------------------------------

with chart_col2:
    with st.container(border=True):

        st.subheader("Top 10 Products")

        st.caption(
            "Identify the top 10 products based on net revenue "
            "or net units kept."
        )

        # -------------------------------------------------
        # 1. SELECT RANKING METRIC
        # -------------------------------------------------

        top_metric = st.radio(
            "Rank products by",
            ["Net Revenue (£)", "Net Units Kept"],
            horizontal=True,
            key="top_products_metric"
        )

        if not filtered_products.empty:

            # -------------------------------------------------
            # 2. SELECT TOP 10 PRODUCTS
            # -------------------------------------------------

            if top_metric == "Net Revenue (£)":

                top_products = (
                    filtered_products
                    .nlargest(10, "Net_Revenue")
                    .copy()
                )

                x_col = "Net_Revenue"
                x_title = "Net Revenue (£)"

            else:

                top_products = (
                    filtered_products
                    .nlargest(10, "Net_Units")
                    .copy()
                )

                x_col = "Net_Units"
                x_title = "Net Units Kept"

            # Rank from highest to lowest
            top_products = top_products.sort_values(
                x_col,
                ascending=False
            ).reset_index(drop=True)

            top_products["Product_Rank"] = (
                np.arange(1, len(top_products) + 1)
            )

            # -------------------------------------------------
            # 3. CREATE PRODUCT LABEL
            # -------------------------------------------------

            top_products["Product_Label"] = (
                top_products["StockCode"].astype(str)
                + " · "
                + top_products["Description"]
                .fillna("Unknown product")
                .astype(str)
            )

            # Reverse order so rank 1 appears at the top
            chart_products = (
                top_products
                .sort_values(x_col, ascending=True)
                .reset_index(drop=True)
            )

            # -------------------------------------------------
            # 4. BAR COLORS
            # -------------------------------------------------

            colors = [
                "#1E3A8A",
                "#1D4ED8",
                "#2563EB",
                "#3B82F6",
                "#60A5FA",
                "#93C5FD",
                "#BFDBFE",
                "#DBEAFE",
                "#E0F2FE",
                "#EFF6FF"
            ]

            bar_colors = colors[:len(chart_products)][::-1]

            # -------------------------------------------------
            # 5. CREATE BAR CHART
            # -------------------------------------------------

            fig_top = px.bar(
                chart_products,
                x=x_col,
                y="Product_Label",
                orientation="h",
                text=x_col,
                custom_data=[
                    "Product_Rank",
                    "StockCode",
                    "Description",
                    "Net_Revenue",
                    "Net_Units",
                    "Orders",
                    "Typical_Price"
                ],
                labels={
                    x_col: x_title,
                    "Product_Label": ""
                }
            )

            fig_top.update_traces(
                marker_color=bar_colors,

                texttemplate=(
                    "£%{x:,.2f}"
                    if x_col == "Net_Revenue"
                    else "%{x:,.0f}"
                ),

                textposition="outside",
                cliponaxis=False,

                hovertemplate=(
                    "<b>Product Rank: %{customdata[0]}</b><br>"
                    "StockCode: %{customdata[1]}<br>"
                    "Product Description: %{customdata[2]}<br>"
                    "Net Revenue: £%{customdata[3]:,.2f}<br>"
                    "Net Units: %{customdata[4]:,.0f}<br>"
                    "Number of Orders: %{customdata[5]:,.0f}<br>"
                    "Median Unit Price: £%{customdata[6]:,.2f}"
                    "<extra></extra>"
                )
            )

            # -------------------------------------------------
            # 6. CHART LAYOUT
            # -------------------------------------------------

            fig_top.update_layout(
                template="plotly_white",
                height=500,

                title=dict(
                    text=f"Top 10 Products by {x_title}",
                    x=0.5,
                    xanchor="center",
                    font=dict(
                        size=14,
                        color="#172033"
                    )
                ),

                xaxis_title=x_title,
                yaxis_title="",

                margin=dict(
                    l=10,
                    r=100,
                    t=50,
                    b=10
                ),

                yaxis=dict(
                    categoryorder="array",
                    categoryarray=chart_products[
                        "Product_Label"
                    ].tolist()
                ),

                showlegend=False,

                hoverlabel=dict(
                    bgcolor="white",
                    font_size=12
                )
            )

            # -------------------------------------------------
            # 7. DISPLAY CHART ONLY
            # -------------------------------------------------

            st.plotly_chart(
                fig_top,
                width="stretch",
                key="top_products_chart"
            )

        else:

            st.info(
                "No products match the selected filters."
            )

# =========================================================
# 5. RISK MONITOR + PARETO ANALYSIS
# =========================================================

st.divider()
st.subheader("Risk & Action Monitor")

st.caption(
    "Monitor returned value and products with repeat return invoices."
)

risk_col, pareto_col = st.columns(2, gap="large")




# ---------------------------------------------------------
# 5.1 RISK MONITOR
# ---------------------------------------------------------

with risk_col:
    with st.container(border=True):

        st.markdown("### Risk Monitor")

        st.caption(
            "Identify products with high returned value and repeated returns."
        )

        risk_metric = st.radio(
            "Monitor",
            [
                "Returned Value (£)",
                "Repeat Return Invoices"
            ],
            horizontal=True,
            key="risk_monitor_metric"
        )

        # -------------------------------------------------
        # PREPARE RISK DATA
        # -------------------------------------------------

        risk_data = filtered_products.copy()

        # Ensure numeric return columns
        for col in [
            "Returned_Value",
            "Return_Invoices",
            "Units_Returned",
            "Units_Sold"
        ]:
            if col in risk_data.columns:
                risk_data[col] = pd.to_numeric(
                    risk_data[col],
                    errors="coerce"
                ).fillna(0)

        # Product label for the chart
        risk_data["Product_Label"] = (
            risk_data["StockCode"].astype(str)
            + " · "
            + risk_data["Description"]
            .fillna("Unknown product")
            .astype(str)
        )

        # -------------------------------------------------
        # RETURN RATE
        # -------------------------------------------------

        return_rate_column = _first_existing_column(
            risk_data,
            [
                "Return_Rate_Pct",
                "Return_Rate_Percent",
                "Return_Rate_%",
                "Return_Rate"
            ]
        )

        if return_rate_column:

            risk_data["Return_Rate_Display"] = pd.to_numeric(
                risk_data[return_rate_column],
                errors="coerce"
            )

            # Convert decimal rates (e.g. 0.15) to percentages
            if (
                return_rate_column == "Return_Rate"
                and risk_data["Return_Rate_Display"].dropna().size > 0
                and risk_data["Return_Rate_Display"].dropna().abs().max() <= 1
            ):
                risk_data["Return_Rate_Display"] *= 100

        elif (
            "Units_Returned" in risk_data.columns
            and "Units_Sold" in risk_data.columns
        ):

            risk_data["Return_Rate_Display"] = np.where(
                risk_data["Units_Sold"] > 0,
                (
                    risk_data["Units_Returned"]
                    / risk_data["Units_Sold"]
                ) * 100,
                np.nan
            )

        else:
            risk_data["Return_Rate_Display"] = np.nan

        # -------------------------------------------------
        # RECOMMENDED ACTION
        # -------------------------------------------------

        if "Recommended_Action" not in risk_data.columns:
            risk_data["Recommended_Action"] = ""

        def get_recommended_action(row):

            existing_action = row.get("Recommended_Action", "")

            if pd.notna(existing_action) and str(existing_action).strip():
                return str(existing_action)

            returned_value = row.get("Returned_Value", 0)
            return_invoices = row.get("Return_Invoices", 0)
            return_rate = row.get("Return_Rate_Display", np.nan)

            # High return risk
            if (
                return_invoices >= 3
                or (
                    pd.notna(return_rate)
                    and return_rate >= 20
                )
            ):
                return (
                    "High Risk: Investigate product quality "
                    "and return reasons."
                )

            # Moderate return risk
            elif (
                return_invoices >= 2
                or (
                    pd.notna(return_rate)
                    and return_rate >= 10
                )
            ):
                return (
                    "Monitor Returns: Review customer feedback "
                    "and product condition."
                )

            # Lower return risk
            elif returned_value > 0 or return_invoices > 0:
                return (
                    "Monitor: Track future returns "
                    "and check product descriptions."
                )

            else:
                return "No immediate action required."

        risk_data["Recommended_Action"] = risk_data.apply(
            get_recommended_action,
            axis=1
        )

        # -------------------------------------------------
        # SELECT RISK METRIC
        # -------------------------------------------------

        if risk_metric == "Returned Value (£)":

            risk_data = (
                risk_data[
                    risk_data["Returned_Value"] > 0
                ]
                .nlargest(10, "Returned_Value")
                .sort_values("Returned_Value")
            )

            risk_x = "Returned_Value"
            risk_axis = "Returned Value (£)"

        else:

            risk_data = (
                risk_data[
                    risk_data["Return_Invoices"] > 0
                ]
                .nlargest(10, "Return_Invoices")
                .sort_values("Return_Invoices")
            )

            risk_x = "Return_Invoices"
            risk_axis = "Number of Return Invoices"

        # -------------------------------------------------
        # DISPLAY RISK CHART
        # -------------------------------------------------

        if not risk_data.empty:

            risk_data = risk_data.reset_index(drop=True)

            # Rank products by selected risk metric
            risk_data["Product_Rank"] = (
                risk_data[risk_x]
                .rank(
                    method="first",
                    ascending=False
                )
                .astype(int)
            )

            risk_colors = [
             "#7F1D1D",  
             "#991B1B",  
             "#B91C1C",  
             "#DC2626",  
             "#EA580C",  
             "#F97316",  
             "#EAB308",  
             "#FACC15",  
             "#86A789",  
             "#16A34A"
            ]

            bar_colors = risk_colors[:len(risk_data)][::-1]

            fig_risk = px.bar(
                risk_data,
                x=risk_x,
                y="Product_Label",
                orientation="h",
                custom_data=[
                    "Product_Rank",
                    "StockCode",
                    "Description",
                    "Returned_Value",
                    "Return_Invoices",
                    "Return_Rate_Display",
                    "Recommended_Action"
                ],
                labels={
                    risk_x: risk_axis,
                    "Product_Label": ""
                }
            )

            fig_risk.update_traces(
                marker_color=bar_colors,
                text=risk_data[risk_x].map(
                    lambda value:
                        f"£{value:,.2f}"
                        if risk_x == "Returned_Value"
                        else f"{value:,.0f}"
                ),
                textposition="outside",
                cliponaxis=False,
                hovertemplate=(
                    "<b>Rank %{customdata[0]}</b><br>"
                    "StockCode: %{customdata[1]}<br>"
                    "Product: %{customdata[2]}<br>"
                    "Returned Value: £%{customdata[3]:,.2f}<br>"
                    "Return Invoices: %{customdata[4]:,.0f}<br>"
                    "Return Rate: %{customdata[5]:.2f}%<br>"
                    "Recommended Action: %{customdata[6]}"
                    "<extra></extra>"
                )
            )

            fig_risk.update_layout(
                template="plotly_white",
                height=500,
                xaxis_title=risk_axis,
                yaxis_title="",
                showlegend=False,
                margin=dict(
                    l=10,
                    r=75,
                    t=30,
                    b=10
                )
            )

            # Display chart only — no selected details panel
            st.plotly_chart(
                fig_risk,
                width="stretch",
                key="risk_monitor_chart"
            )

        else:

            st.info(
                f"No products found for {risk_metric.lower()}."
            )



# ---------------------------------------------------------
# 5.2 PARETO ANALYSIS (80/20 RULE)
# ---------------------------------------------------------

with pareto_col:
    with st.container(border=True):

        st.markdown("### Pareto Analysis (80/20 Rule)")

        st.caption(
            "Identify how a small share of products contributes "
            "to total net revenue."
        )

        # -------------------------------------------------
        # 1. PREPARE PRODUCT DATA
        # -------------------------------------------------

        earners = (
            filtered_products[
                filtered_products["Net_Revenue"] > 0
            ]
            .sort_values(
                "Net_Revenue",
                ascending=False
            )
            .reset_index(drop=True)
            .copy()
        )

        n_earners = len(earners)

        if n_earners > 0:

            total_revenue = earners["Net_Revenue"].sum()

            # Product rank
            earners["Product_Rank"] = np.arange(
                1,
                n_earners + 1
            )

            # Revenue contribution of each product
            earners["Revenue_Contribution_Pct"] = (
                earners["Net_Revenue"]
                / total_revenue
                * 100
            )

            # Cumulative revenue percentage
            earners["Cumulative_Revenue_Pct"] = (
                earners["Net_Revenue"].cumsum()
                / total_revenue
                * 100
            )

            cum_rev_pct = earners[
                "Cumulative_Revenue_Pct"
            ].values

            # Product percentage on X-axis
            x_prod_pct = (
                earners["Product_Rank"]
                / n_earners
                * 100
            )

            # Number of products needed to reach 80% revenue
            n_80 = int(
                np.searchsorted(cum_rev_pct, 80) + 1
            )

            earners["In_Top_80_Pct"] = (
                earners["Product_Rank"] <= n_80
            )

            pct_80 = n_80 / n_earners * 100

            # Top 20% calculation
            idx_20 = max(
                int(round(n_earners * 0.20)),
                1
            )

            idx_20 = min(idx_20, n_earners)

            rev_at_20 = cum_rev_pct[idx_20 - 1]

            actual_20_pct = (
                idx_20 / n_earners * 100
            )

            # -------------------------------------------------
            # 2. KPI METRICS
            # -------------------------------------------------

            metric_col1, metric_col2 = st.columns(2)

            with metric_col1:
                st.metric(
                    "Products Generating 80% Revenue",
                    f"{n_80:,}",
                    f"{pct_80:.1f}% of catalog"
                )

            with metric_col2:
                st.metric(
                    "Revenue from Top 20%",
                    f"{rev_at_20:.1f}%",
                    f"{actual_20_pct:.1f}% of products"
                )

            # -------------------------------------------------
            # 3. CREATE PARETO CHART
            # -------------------------------------------------

            fig_pareto = go.Figure()

            # Actual cumulative revenue line
            # First point (0, 0) is a reference point.
            fig_pareto.add_trace(
                go.Scatter(
                    x=np.r_[0, x_prod_pct],
                    y=np.r_[0, cum_rev_pct],
                    mode="lines+markers",
                    name="Actual cumulative revenue",
                    line=dict(
                        color="#0877B9",
                        width=3
                    ),
                    marker=dict(
                        size=6,
                        color="#0877B9"
                    ),
                    fill="tozeroy",
                    fillcolor="rgba(56, 189, 248, 0.20)",
                    customdata=np.array(
                        [
                            ["", "", 0, 0, 0, ""]
                        ] + [
                            [
                                row["StockCode"],
                                row["Description"],
                                row["Net_Revenue"],
                                row["Revenue_Contribution_Pct"],
                                row["Cumulative_Revenue_Pct"],
                                "Yes" if row["In_Top_80_Pct"] else "No"
                            ]
                            for _, row in earners.iterrows()
                        ],
                        dtype=object
                    ),
                    hovertemplate=(
                        "<b>Product Details</b><br>"
                        "Product Rank: %{pointNumber}<br>"
                        "Products: %{x:.2f}%<br>"
                        "Cumulative Revenue: %{y:.2f}%<br>"
                        "StockCode: %{customdata[0]}<br>"
                        "Description: %{customdata[1]}<br>"
                        "Net Revenue: £%{customdata[2]:,.2f}<br>"
                        "Revenue Contribution: %{customdata[3]:.2f}%<br>"
                        "Cumulative Revenue: %{customdata[4]:.2f}%<br>"
                        "Belongs to Top 80%: %{customdata[5]}"
                        "<extra></extra>"
                    )
                )
            )

            # Equal revenue reference line
            fig_pareto.add_trace(
                go.Scatter(
                    x=[0, 100],
                    y=[0, 100],
                    mode="lines",
                    name="Equal revenue across all products",
                    line=dict(
                        color="#94A3B8",
                        width=1.5,
                        dash="dash"
                    ),
                    hoverinfo="skip"
                )
            )

            # Important 20% and 80% reference points
            fig_pareto.add_trace(
                go.Scatter(
                    x=[actual_20_pct, pct_80],
                    y=[rev_at_20, 80],
                    mode="markers",
                    name="Key points",
                    marker=dict(
                        color=["#0877B9", "#F59E0B"],
                        size=11,
                        line=dict(
                            color="white",
                            width=1.5
                        )
                    ),
                    hovertemplate=(
                        "Products: %{x:.1f}%<br>"
                        "Revenue: %{y:.1f}%"
                        "<extra></extra>"
                    )
                )
            )

            # -------------------------------------------------
            # 4. ANNOTATIONS
            # -------------------------------------------------

            fig_pareto.add_annotation(
                x=actual_20_pct,
                y=rev_at_20,
                text=(
                    f"<b>Top 20% ({idx_20:,} items)</b><br>"
                    f"= {rev_at_20:.1f}% of revenue"
                ),
                showarrow=True,
                arrowhead=2,
                arrowcolor="#0877B9",
                arrowwidth=1.5,
                ax=85,
                ay=75,
                bgcolor="white",
                bordercolor="#0877B9",
                borderwidth=1.2,
                borderpad=6,
                font=dict(
                    size=10,
                    color="#0877B9"
                )
            )

            fig_pareto.add_annotation(
                x=pct_80,
                y=80,
                text=(
                    "<b>80% revenue reached at</b><br>"
                    f"{n_80:,} items ({pct_80:.1f}% of catalog)"
                ),
                showarrow=True,
                arrowhead=2,
                arrowcolor="#F59E0B",
                arrowwidth=1.5,
                ax=-85,
                ay=-10,
                bgcolor="white",
                bordercolor="#F59E0B",
                borderwidth=1.2,
                borderpad=6,
                font=dict(
                    size=10,
                    color="#92400E"
                )
            )

            # -------------------------------------------------
            # 5. CHART LAYOUT
            # -------------------------------------------------

            fig_pareto.update_layout(
                template="plotly_white",
                height=500,

                title=dict(
                    text=(
                        f"The 80/20 Rule: {pct_80:.1f}% of Products "
                        f"({n_80:,} Items) Generate 80% of Revenue"
                    ),
                    x=0.5,
                    xanchor="center",
                    font=dict(
                        size=14,
                        color="#172033"
                    )
                ),

                xaxis=dict(
                    title="Share of Products Ranked by Revenue (%)",
                    range=[0, 100],
                    tickvals=[0, 20, 40, 60, 80, 100],
                    ticksuffix="%",
                    showgrid=False
                ),

                yaxis=dict(
                    title="Cumulative Share of Net Revenue (%)",
                    range=[0, 103],
                    tickvals=[0, 20, 40, 60, 80, 100],
                    ticksuffix="%",
                    gridcolor="#E5E7EB"
                ),

                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=-0.25,
                    xanchor="right",
                    x=1,
                    font=dict(size=9)
                ),

                margin=dict(
                    l=15,
                    r=15,
                    t=75,
                    b=75
                ),

                hovermode="closest"
            )

            # -------------------------------------------------
            # 6. DISPLAY CHART ONLY
            # -------------------------------------------------

            st.plotly_chart(
                fig_pareto,
                width="stretch",
                key="pareto_analysis_chart"
            )

        else:

            st.info(
                "No positive net revenue data available "
                "for Pareto analysis."
            )

# =========================================================
# 6. PRICE TIER & ORDER SIZE ANALYSIS
# =========================================================

st.divider()
st.header("Price Tier & Order Size Analysis")

col1, col2 = st.columns(2, gap="large")




# ---------------------------------------------------------
# 6.1 PRICE TIER DISTRIBUTION
# ---------------------------------------------------------

with col1:
    with st.container(border=True):

        st.subheader("Price Tier Distribution")

        st.caption(
            "Analyze order distribution and product demand "
            "across different price tiers."
        )

        # -------------------------------------------------
        # SELECT CHART METRIC
        # -------------------------------------------------

        price_tier_metric = st.radio(
            "Select metric:",
            [
                "Share of Order Lines (%)",
                "Median Net Units"
            ],
            horizontal=True,
            key="price_tier_metric"
        )

        price_tier_order = [
            "£1 or less",
            "£1–£2",
            "£2–£5",
            "£5–£10",
            "Over £10"
        ]

        price_tier_chart = price_tiers.copy()

        price_tier_chart["Price_Tier"] = pd.Categorical(
            price_tier_chart["Price_Tier"],
            categories=price_tier_order,
            ordered=True
        )

        price_tier_chart = (
            price_tier_chart
            .sort_values("Price_Tier")
            .reset_index(drop=True)
        )

        # -------------------------------------------------
        # CHART METRIC
        # -------------------------------------------------

        if price_tier_metric == "Share of Order Lines (%)":

            y_column = "Order_Lines_Pct"
            y_title = "Share of Order Lines (%)"
            chart_title = "Order Line Share by Price Tier"
            text_format = "%{text:.2f}%"

        else:

            y_column = "Median_Net_Units"
            y_title = "Median Net Units"
            chart_title = "Typical Demand by Price Tier"
            text_format = "%{text:,.0f}"

        # -------------------------------------------------
        # PRICE TIER BAR CHART
        # -------------------------------------------------

        fig_price_tier = px.bar(
            price_tier_chart,
            x="Price_Tier",
            y=y_column,
            color=y_column,
            text=y_column,
            title=chart_title,
            labels={
                "Price_Tier": "Price Tier",
                y_column: y_title
            },
            color_continuous_scale="Blues"
        )

        fig_price_tier.update_traces(
            texttemplate=text_format,
            textposition="outside",
            customdata=price_tier_chart[
                ["Order_Lines", "Catalog_Products"]
            ].to_numpy(),
            hovertemplate=(
                "<b>Price Tier: %{x}</b><br>"
                + y_title + ": %{y:,.2f}<br>"
                + "Order Lines: %{customdata[0]:,.0f}<br>"
                + "Catalog Items: %{customdata[1]:,.0f}"
                + "<extra></extra>"
            )
        )

        fig_price_tier.update_layout(
            template="plotly_white",
            height=450,
            showlegend=False,
            coloraxis_showscale=False,
            xaxis_title="Price Tier",
            yaxis_title=y_title,
            margin=dict(
                t=65,
                b=40,
                l=40,
                r=20
            )
        )

        # -------------------------------------------------
        # DISPLAY CHART ONLY
        # -------------------------------------------------

        st.plotly_chart(
            fig_price_tier,
            width="stretch",
            key="price_tier_chart"
        )





# ---------------------------------------------------------
# 6.2 ORDER LINE ANALYSIS
# ---------------------------------------------------------

with col2:
    with st.container(border=True):

        st.subheader("Order Line Analysis")

        st.caption(
            "Compare order size categories by order lines "
            "and revenue contribution."
        )

        # -------------------------------------------------
        # 1. PREPARE ORDER SIZE DATA
        # -------------------------------------------------

        order_size_chart = order_sizes.copy()

        order_size_order = [
            "1–5 units",
            "6–11 units",
            "12–23 units",
            "24–99 units",
            "100+ units"
        ]

        order_size_chart["Order_Size_Group"] = (
            order_size_chart["Order_Size_Group"].astype(str)
        )

        order_size_chart = (
            order_size_chart
            .sort_values(
                "Order_Size_Group",
                key=lambda s: s.map({
                    category: i
                    for i, category in enumerate(order_size_order)
                }).fillna(999)
            )
            .reset_index(drop=True)
        )

        # -------------------------------------------------
        # 2. FIND DETAIL COLUMNS
        # -------------------------------------------------

        catalog_column = _first_existing_column(
            order_size_chart,
            [
                "Catalog_Items",
                "Catalog_Products",
                "Catalog_Item_Count",
                "Unique_Products"
            ]
        )

        median_units_column = _first_existing_column(
            order_size_chart,
            [
                "Median_Units_Per_Order_Line",
                "Median_Units",
                "Median_Net_Units"
            ]
        )

        total_units_column = _first_existing_column(
            order_size_chart,
            [
                "Total_Units",
                "Total_Quantity",
                "Total_Net_Units"
            ]
        )

        revenue_column = _first_existing_column(
            order_size_chart,
            [
                "Total_Revenue",
                "Net_Revenue",
                "Revenue"
            ]
        )

        # -------------------------------------------------
        # 3. CREATE DISPLAY VALUES
        # -------------------------------------------------

        def format_detail_column(data, column, value_type):

            if column is None:
                return ["Not available"] * len(data)

            values = pd.to_numeric(
                data[column],
                errors="coerce"
            )

            formatted = []

            for value in values:

                if pd.isna(value):
                    formatted.append("Not available")

                elif value_type == "currency":
                    formatted.append(f"£{value:,.2f}")

                elif value_type == "integer":
                    formatted.append(f"{value:,.0f}")

                elif value_type == "decimal":
                    formatted.append(f"{value:,.2f}")

                else:
                    formatted.append(str(value))

            return formatted

        order_size_chart["Detail_Order_Lines"] = (
            format_detail_column(
                order_size_chart,
                "Order_Lines",
                "integer"
            )
        )

        order_size_chart["Detail_Catalog_Items"] = (
            format_detail_column(
                order_size_chart,
                catalog_column,
                "integer"
            )
        )

        order_size_chart["Detail_Median_Units"] = (
            format_detail_column(
                order_size_chart,
                median_units_column,
                "decimal"
            )
        )

        order_size_chart["Detail_Total_Units"] = (
            format_detail_column(
                order_size_chart,
                total_units_column,
                "integer"
            )
        )

        order_size_chart["Detail_Total_Revenue"] = (
            format_detail_column(
                order_size_chart,
                revenue_column,
                "currency"
            )
        )

        # -------------------------------------------------
        # 4. PREPARE GROUPED BAR CHART DATA
        # -------------------------------------------------

        order_size_long = order_size_chart.melt(
            id_vars=[
                "Order_Size_Group",
                "Detail_Order_Lines",
                "Detail_Catalog_Items",
                "Detail_Median_Units",
                "Detail_Total_Units",
                "Detail_Total_Revenue"
            ],
            value_vars=[
                "Lines_Pct",
                "Revenue_Pct"
            ],
            var_name="Metric",
            value_name="Percentage"
        )

        order_size_long["Metric"] = (
            order_size_long["Metric"].replace({
                "Lines_Pct": "Order Lines (%)",
                "Revenue_Pct": "Revenue Share (%)"
            })
        )

        # -------------------------------------------------
        # 5. GROUPED BAR CHART
        # -------------------------------------------------

        detail_columns = [
            "Detail_Order_Lines",
            "Detail_Catalog_Items",
            "Detail_Median_Units",
            "Detail_Total_Units",
            "Detail_Total_Revenue"
        ]

        fig_order_size = px.bar(
            order_size_long,
            x="Order_Size_Group",
            y="Percentage",
            color="Metric",
            barmode="group",
            text="Percentage",
            custom_data=detail_columns,
            title="Order Lines vs Revenue Share",
            labels={
                "Order_Size_Group": "Order Size Category",
                "Percentage": "Percentage (%)",
                "Metric": ""
            },
            color_discrete_map={
                "Order Lines (%)": "#2563EB",
                "Revenue Share (%)": "#F97316"
            },
            category_orders={
                "Order_Size_Group": order_size_order,
                "Metric": [
                    "Order Lines (%)",
                    "Revenue Share (%)"
                ]
            }
        )

        fig_order_size.update_traces(
            texttemplate="%{text:.2f}%",
            textposition="outside",
            hovertemplate=(
                "<b>Order Size: %{x}</b><br>"
                "Metric: %{fullData.name}<br>"
                "Percentage: %{y:.2f}%<br>"
                "Order Lines: %{customdata[0]}<br>"
                "Catalog Items: %{customdata[1]}<br>"
                "Median Units per Order Line: %{customdata[2]}<br>"
                "Total Units: %{customdata[3]}<br>"
                "Total Revenue: %{customdata[4]}"
                "<extra></extra>"
            )
        )

        fig_order_size.update_layout(
            template="plotly_white",
            height=450,
            xaxis_title="Order Size Category",
            yaxis_title="Percentage (%)",
            legend_title="",
            bargap=0.25,
            bargroupgap=0.08,
            margin=dict(
                t=65,
                b=40,
                l=40,
                r=20
            )
        )

        # -------------------------------------------------
        # 6. DISPLAY CHART ONLY
        # -------------------------------------------------

        st.plotly_chart(
            fig_order_size,
            width="stretch",
            key="order_size_chart"
        )


# =========================================================
# 7. OPERATIONAL ACTION TABLES
# =========================================================

st.divider()
st.subheader("Operational Action Tables")

catalog_tab, large_orders_tab = st.tabs(
    [
        "Catalog Summary (3,913 items)",
        "Large Orders >1,000 Units (104 lines)"
    ]
)


# ---------------------------------------------------------
# 7.1 CATALOG SUMMARY
# ---------------------------------------------------------

with catalog_tab:

    st.caption(
        "Product-level catalog summary with performance "
        "and recommended actions."
    )

    catalog_columns = [
        "StockCode",
        "Description",
        "Product_Role",
        "Units_Sold",
        "Net_Units",
        "Net_Revenue",
        "Typical_Price",
        "Returned_Value",
        "Return_Invoices",
        "Recommended_Action",
    ]

    catalog_columns = [
        col for col in catalog_columns
        if col in filtered_products.columns
    ]

    catalog = (
        filtered_products
        .sort_values("Net_Revenue", ascending=False)
        [catalog_columns]
    )

    st.dataframe(
        catalog,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Net_Revenue": st.column_config.NumberColumn(
                "Net Revenue (£)",
                format="£%.2f"
            ),
            "Typical_Price": st.column_config.NumberColumn(
                "Typical Price (£)",
                format="£%.2f"
            ),
            "Returned_Value": st.column_config.NumberColumn(
                "Returned Value (£)",
                format="£%.2f"
            ),
        },
    )


# ---------------------------------------------------------
# 7.2 LARGE ORDERS
# ---------------------------------------------------------

with large_orders_tab:

    st.caption(
        "Review unusually large order lines exceeding "
        "1,000 units."
    )

    large_order_view = large_orders.loc[
        large_orders["Quantity"] > 1000,
        [
            "InvoiceNo",
            "InvoiceDate",
            "StockCode",
            "Description",
            "Quantity",
            "UnitPrice",
            "Revenue",
        ],
    ].sort_values(
        "Quantity",
        ascending=False
    )

    st.dataframe(
        large_order_view,
        use_container_width=True,
        hide_index=True,
        column_config={
            "UnitPrice": st.column_config.NumberColumn(
                "Unit Price (£)",
                format="£%.2f"
            ),
            "Revenue": st.column_config.NumberColumn(
                "Revenue (£)",
                format="£%.2f"
            ),
            "Quantity": st.column_config.NumberColumn(
                "Quantity",
                format="%d"
            ),
        },
    )


