"""
APL Logistics - Customer, Product and Profitability Performance Dashboard

Day 6: filters are now fully wired up (every chart and KPI responds to the
sidebar selections), and all 4 tabs have real, interactive Plotly charts in
place of the Day 5 placeholders.
"""
import pandas as pd
import streamlit as st

from data_cleaning import clean_dataframe
import analysis
import charts

DEFAULT_DATA_PATH = "APL_Logistics_cleaned.csv.gz"

st.set_page_config(
    page_title="APL Logistics - Profitability Dashboard",
    layout="wide",
)


@st.cache_data(show_spinner="Loading and checking the data...")
def load_and_clean(file) -> tuple[pd.DataFrame, dict]:
    """Load a CSV (uploaded file or default path) and run it through the
    cleaning step every time, regardless of whether it looks clean already.
    This is what makes the dashboard safe to feed a brand-new, unclean file
    later - it never assumes the file has already been cleaned."""
    try:
        raw = pd.read_csv(file, encoding="utf-8", low_memory=False)
    except UnicodeDecodeError:
        # An uploaded file is a stream, not a path - the failed utf-8 attempt
        # above already consumed part of it. Rewind to the very start before
        # trying again, or the retry reads a corrupted, partway-through slice
        # of the file instead of the whole thing.
        if hasattr(file, "seek"):
            file.seek(0)
        raw = pd.read_csv(file, encoding="latin-1", low_memory=False)
    cleaned, report = clean_dataframe(raw)
    return cleaned, report


def render_data_quality_panel(report: dict) -> None:
    with st.sidebar.expander("Data Quality", expanded=False):
        st.caption("Cleaned automatically on load, every time a file is loaded.")
        st.metric("Rows loaded", f"{report['rows_in']:,}")
        st.metric("Rows auto-fixed", f"{report['rows_fixed_total']:,}")
        st.metric("Columns in dataset", f"{report['columns_out']} (none dropped)")

        if report["duplicate_column_pairs"]:
            st.markdown("**Duplicate-looking columns flagged (kept, not removed):**")
            for col_a, col_b in report["duplicate_column_pairs"]:
                st.markdown(f"- `{col_a}` = `{col_b}`")
        else:
            st.markdown("No fully duplicate columns found in this file.")

        st.caption(
            "Profit Margin % is calculated fresh everywhere in this dashboard as "
            "Profit / Sales, rather than trusting any raw ratio column in the file."
        )

        if report["notes"]:
            for note in report["notes"]:
                st.warning(note)


def render_filters(df: pd.DataFrame) -> dict:
    st.sidebar.markdown("### Filters")

    segment_options = ["All Segments"] + sorted(df["Customer Segment"].dropna().unique().tolist()) \
        if "Customer Segment" in df.columns else ["All Segments"]
    segment = st.sidebar.selectbox("Customer Segment", segment_options)

    category_options = ["All Categories"] + sorted(df["Category Name"].dropna().unique().tolist()) \
        if "Category Name" in df.columns else ["All Categories"]
    category = st.sidebar.selectbox("Category", category_options)

    product_options = ["All Products"] + sorted(df["Product Name"].dropna().unique().tolist()) \
        if "Product Name" in df.columns else ["All Products"]
    product = st.sidebar.selectbox("Product", product_options)

    market_options = ["All Markets"] + sorted(df["Market"].dropna().unique().tolist()) \
        if "Market" in df.columns else ["All Markets"]
    market = st.sidebar.selectbox("Market / Region", market_options)

    discount_range = st.sidebar.slider("Discount Rate", 0, 25, (0, 25), format="%d%%")

    active = []
    if segment != "All Segments":
        active.append(f"Segment = {segment}")
    if category != "All Categories":
        active.append(f"Category = {category}")
    if product != "All Products":
        active.append(f"Product = {product}")
    if market != "All Markets":
        active.append(f"Market = {market}")
    if discount_range != (0, 25):
        active.append(f"Discount {discount_range[0]}-{discount_range[1]}%")
    if active:
        st.sidebar.caption("Active filters: " + "; ".join(active))
    else:
        st.sidebar.caption("No filters applied - showing all data.")

    return {
        "segment": segment,
        "category": category,
        "product": product,
        "market": market,
        "discount_range": discount_range,
    }


def _abbreviate_money(value: float) -> str:
    """$36,784,734.31 -> '$36.8M'. Falls back to the plain number below $1K."""
    abs_value = abs(value)
    if abs_value >= 1_000_000_000:
        return f"${value / 1_000_000_000:,.1f}B"
    if abs_value >= 1_000_000:
        return f"${value / 1_000_000:,.1f}M"
    if abs_value >= 1_000:
        return f"${value / 1_000:,.1f}K"
    return f"${value:,.0f}"


def render_kpi_row(df: pd.DataFrame) -> None:
    kpis = analysis.compute_kpis(df)
    total_revenue = kpis["total_revenue"]
    total_profit = kpis["total_profit"]
    margin = kpis["margin_pct"]
    total_orders = kpis["total_orders"]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        "Total Revenue",
        _abbreviate_money(total_revenue) if total_revenue is not None else "n/a",
        help=f"Exact: ${total_revenue:,.2f}" if total_revenue is not None else None,
    )
    col2.metric(
        "Total Profit",
        _abbreviate_money(total_profit) if total_profit is not None else "n/a",
        help=f"Exact: ${total_profit:,.2f}" if total_profit is not None else None,
    )
    col3.metric(
        "Profit Margin",
        f"{margin:.2f}%" if margin is not None else "n/a",
        help=f"Exact: {margin:.4f}%" if margin is not None else None,
    )
    col4.metric(
        "Total Orders",
        f"{total_orders:,}",
        help=f"Exact: {total_orders:,} rows match the current filters",
    )


def render_revenue_profit_tab(df: pd.DataFrame) -> None:
    render_kpi_row(df)

    if df.empty:
        st.warning("No rows match the current filters. Try widening your selection.")
        return

    st.markdown("#### Trends")
    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        fig = charts.revenue_profit_trend_chart(analysis.revenue_profit_by_year(df))
        if fig is not None:
            st.plotly_chart(fig, use_container_width=True, key="overview_revenue_trend")
        else:
            st.info("No Order Date column available to chart a year-by-year trend.")
    with chart_col2:
        fig = charts.margin_by_discount_chart(analysis.margin_by_discount_band(df))
        if fig is not None:
            st.plotly_chart(fig, use_container_width=True, key="overview_margin_by_discount")
        else:
            st.info("Not enough data to chart margin by discount band.")

    st.markdown("#### Breakdowns")
    chart_col3, chart_col4 = st.columns(2)
    with chart_col3:
        fig = charts.top_products_chart(analysis.top_products(df, 10))
        if fig is not None:
            st.plotly_chart(fig, use_container_width=True, key="overview_top_products")
        else:
            st.info("No product data available for this selection.")
    with chart_col4:
        fig = charts.profit_by_market_chart(analysis.profit_by_market(df))
        if fig is not None:
            st.plotly_chart(fig, use_container_width=True, key="overview_profit_by_market")
        else:
            st.info("No market data available for this selection.")


def render_customer_value_tab(df: pd.DataFrame) -> None:
    if df.empty:
        st.warning("No rows match the current filters. Try widening your selection.")
        return

    cs = analysis.customer_summary(df)
    if cs.empty:
        st.info("This file doesn't have the customer columns needed for this view.")
        return

    st.caption(
        "Value tiers (High / Medium / Low / Loss-Making) are recalculated live for "
        "whatever customers are in the current filter selection, based on each "
        "customer's total profit in that selection."
    )

    col1, col2 = st.columns(2)
    with col1:
        fig = charts.customer_bar_chart(cs, n=15, ascending=False, title="Top 15 Customers by Profit")
        if fig is not None:
            st.plotly_chart(fig, use_container_width=True, key="customer_top15")
    with col2:
        fig = charts.customer_bar_chart(cs, n=15, ascending=True, title="Bottom 15 Customers by Profit")
        if fig is not None:
            st.plotly_chart(fig, use_container_width=True, key="customer_bottom15")

    fig = charts.value_tier_chart(cs)
    if fig is not None:
        st.plotly_chart(fig, use_container_width=True, key="customer_value_tiers")


def render_product_category_tab(df: pd.DataFrame) -> None:
    if df.empty:
        st.warning("No rows match the current filters. Try widening your selection.")
        return

    fig = charts.top_products_chart(analysis.top_products(df, 15), title="Top 15 Products by Profit")
    if fig is not None:
        st.plotly_chart(fig, use_container_width=True, key="product_tab_top_products")
    else:
        st.info("No product data available for this selection.")

    pivot = analysis.category_market_margin(df)
    fig = charts.category_market_heatmap(pivot)
    if fig is not None:
        st.plotly_chart(fig, use_container_width=True, key="product_tab_heatmap")
    else:
        st.info("Not enough category/market data available for this selection to build a heatmap.")


def render_discount_impact_tab(df: pd.DataFrame) -> None:
    if df.empty:
        st.warning("No rows match the current filters. Try widening your selection.")
        return

    fig = charts.margin_by_discount_chart(analysis.margin_by_discount_band(df))
    if fig is not None:
        st.plotly_chart(fig, use_container_width=True, key="discount_tab_margin_by_band")
    else:
        st.info("Not enough data to chart margin by discount band.")

    st.markdown("#### What-if: pick a discount rate")
    st.caption(
        "This looks up the actual historical margin for orders in that discount "
        "range within your current filters - it's a real historical lookup, not "
        "a prediction model."
    )
    target_rate = st.slider("Discount rate to test", 0, 25, 10, format="%d%%", key="whatif_rate")
    current_margin = analysis.compute_kpis(df)["margin_pct"]
    projected_margin = analysis.whatif_discount_margin(df, target_rate)

    fig = charts.whatif_comparison_chart(current_margin, projected_margin, target_rate)
    if fig is not None:
        st.plotly_chart(fig, use_container_width=True, key="discount_tab_whatif")
    else:
        st.info("Not enough data in this discount range to show a what-if comparison.")


def main() -> None:
    st.markdown(
        "## APL Logistics - Profitability Dashboard\n"
        "Customer, Product & Profitability Performance Analysis"
    )

    uploaded = st.sidebar.file_uploader("Upload a data file (optional)", type=["csv"])
    data_source = uploaded if uploaded is not None else DEFAULT_DATA_PATH

    df, report = load_and_clean(data_source)
    render_data_quality_panel(report)
    filters = render_filters(df)
    filtered_df = analysis.apply_filters(df, filters)

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Revenue & Profit Overview",
            "Customer Value",
            "Product & Category Performance",
            "Discount Impact Analyzer",
        ]
    )
    with tab1:
        render_revenue_profit_tab(filtered_df)
    with tab2:
        render_customer_value_tab(filtered_df)
    with tab3:
        render_product_category_tab(filtered_df)
    with tab4:
        render_discount_impact_tab(filtered_df)


if __name__ == "__main__":
    main()
