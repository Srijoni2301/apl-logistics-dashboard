"""
Analysis helpers for the APL Logistics dashboard (Day 6).

This module does the actual number-crunching: applying the sidebar filters,
and building the small summary tables that each chart is drawn from. Keeping
this separate from app.py means the logic here can be tested directly with
plain pandas, without needing Streamlit or Plotly installed.

Profit Margin % is always calculated the same way everywhere in this file:
Profit / Revenue, using "Order Profit Per Order" and "Sales" - never the raw
"Order Item Profit Ratio" column. This matches the Day 1 decision to use one
single, consistent, explainable margin formula throughout the project.
"""
from __future__ import annotations  # lets newer type-hint syntax work on Python 3.9 too

import pandas as pd

REVENUE_COL = "Sales"
PROFIT_COL = "Order Profit Per Order"

# Same discount bands used in the Day 4 analysis, so the dashboard's numbers
# line up with the research paper. No order in the dataset exceeds 25%
# discount, so the bands stop there.
DISCOUNT_BAND_BINS = [-0.001, 0.0, 0.05, 0.10, 0.15, 0.20, 0.25]
DISCOUNT_BAND_LABELS = ["0%", "0-5%", "5-10%", "10-15%", "15-20%", "20-25%"]


def apply_filters(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    """Return the subset of df matching the sidebar filter selections.
    Never modifies df in place; never drops or adds columns."""
    out = df

    if filters.get("segment") not in (None, "All Segments") and "Customer Segment" in out.columns:
        out = out[out["Customer Segment"] == filters["segment"]]

    if filters.get("category") not in (None, "All Categories") and "Category Name" in out.columns:
        out = out[out["Category Name"] == filters["category"]]

    if filters.get("product") not in (None, "All Products") and "Product Name" in out.columns:
        out = out[out["Product Name"] == filters["product"]]

    if filters.get("market") not in (None, "All Markets") and "Market" in out.columns:
        out = out[out["Market"] == filters["market"]]

    if filters.get("discount_range") and "Order Item Discount Rate" in out.columns:
        low, high = filters["discount_range"]
        rate = out["Order Item Discount Rate"] * 100
        out = out[(rate >= low) & (rate <= high)]

    return out


def compute_kpis(df: pd.DataFrame) -> dict:
    has_revenue = REVENUE_COL in df.columns
    has_profit = PROFIT_COL in df.columns
    total_revenue = df[REVENUE_COL].sum() if has_revenue else None
    total_profit = df[PROFIT_COL].sum() if has_profit else None
    margin = (total_profit / total_revenue * 100) if total_revenue else None
    return {
        "total_revenue": total_revenue,
        "total_profit": total_profit,
        "margin_pct": margin,
        "total_orders": len(df),
    }


def add_discount_band(df: pd.DataFrame) -> pd.DataFrame:
    """Adds a temporary 'Discount Band' column for grouping/charting only.
    Not part of the cleaning step and never written back to any saved file."""
    out = df.copy()
    if "Order Item Discount Rate" in out.columns:
        out["Discount Band"] = pd.cut(
            out["Order Item Discount Rate"],
            bins=DISCOUNT_BAND_BINS,
            labels=DISCOUNT_BAND_LABELS,
        )
    return out


def margin_by_discount_band(df: pd.DataFrame) -> pd.DataFrame:
    if "Order Item Discount Rate" not in df.columns or REVENUE_COL not in df.columns or PROFIT_COL not in df.columns:
        return pd.DataFrame(columns=["Discount Band", "Revenue", "Profit", "Margin %", "Orders"])
    banded = add_discount_band(df)
    grouped = banded.groupby("Discount Band", observed=True).agg(
        Revenue=(REVENUE_COL, "sum"),
        Profit=(PROFIT_COL, "sum"),
        Orders=(REVENUE_COL, "count"),
    ).reset_index()
    grouped["Margin %"] = (grouped["Profit"] / grouped["Revenue"] * 100).where(grouped["Revenue"] != 0)
    grouped["Discount Band"] = pd.Categorical(grouped["Discount Band"], categories=DISCOUNT_BAND_LABELS, ordered=True)
    return grouped.sort_values("Discount Band")


def revenue_profit_by_year(df: pd.DataFrame) -> pd.DataFrame:
    if "Order Date" not in df.columns or REVENUE_COL not in df.columns or PROFIT_COL not in df.columns:
        return pd.DataFrame(columns=["Year", "Revenue", "Profit"])
    dates = pd.to_datetime(df["Order Date"], errors="coerce")
    temp = df.assign(Year=dates.dt.year).dropna(subset=["Year"])
    grouped = temp.groupby("Year").agg(
        Revenue=(REVENUE_COL, "sum"),
        Profit=(PROFIT_COL, "sum"),
    ).reset_index()
    grouped["Year"] = grouped["Year"].astype(int)
    return grouped.sort_values("Year")


def top_products(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    if "Product Name" not in df.columns or REVENUE_COL not in df.columns or PROFIT_COL not in df.columns:
        return pd.DataFrame(columns=["Product Name", "Revenue", "Profit", "Margin %"])
    grouped = df.groupby("Product Name").agg(
        Revenue=(REVENUE_COL, "sum"),
        Profit=(PROFIT_COL, "sum"),
    ).reset_index()
    grouped["Margin %"] = (grouped["Profit"] / grouped["Revenue"] * 100).where(grouped["Revenue"] != 0)
    return grouped.sort_values("Profit", ascending=False).head(n)


def profit_by_market(df: pd.DataFrame) -> pd.DataFrame:
    if "Market" not in df.columns or REVENUE_COL not in df.columns or PROFIT_COL not in df.columns:
        return pd.DataFrame(columns=["Market", "Revenue", "Profit", "Margin %"])
    grouped = df.groupby("Market").agg(
        Revenue=(REVENUE_COL, "sum"),
        Profit=(PROFIT_COL, "sum"),
    ).reset_index()
    grouped["Margin %"] = (grouped["Profit"] / grouped["Revenue"] * 100).where(grouped["Revenue"] != 0)
    return grouped.sort_values("Profit", ascending=False)


def customer_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per customer, for the data currently in view (i.e. after
    filters). Value tiers are computed fresh on whatever is passed in, so
    they reflect the current filter selection rather than a fixed, global
    cutoff. This is a deliberate Day 6 design choice - flagging it so it can
    be discussed: Day 4's tiers used fixed dataset-wide cutoffs, this view
    recalculates them live for whatever slice of data you're looking at."""
    needed = {"Customer Id", REVENUE_COL, PROFIT_COL}
    if not needed.issubset(df.columns):
        return pd.DataFrame(columns=["Customer Id", "Customer Name", "Revenue", "Profit", "Margin %", "Orders", "Value Tier"])

    if "Customer Fname" in df.columns and "Customer Lname" in df.columns:
        name_series = (df["Customer Fname"].astype(str) + " " + df["Customer Lname"].astype(str))
    else:
        name_series = df["Customer Id"].astype(str)

    temp = df.assign(**{"Customer Name": name_series})
    grouped = temp.groupby(["Customer Id", "Customer Name"]).agg(
        Revenue=(REVENUE_COL, "sum"),
        Profit=(PROFIT_COL, "sum"),
        Orders=(REVENUE_COL, "count"),
    ).reset_index()
    grouped["Margin %"] = (grouped["Profit"] / grouped["Revenue"] * 100).where(grouped["Revenue"] != 0)

    # Many customers in this dataset share the exact same first+last name
    # (different people, different Customer Ids). "Customer Label" adds the
    # ID so each customer gets its own unique row on a chart - without this,
    # two different "Mary Smith" customers would visually collapse into one
    # bar on a chart that only shows names.
    grouped["Customer Label"] = grouped["Customer Name"] + " (ID " + grouped["Customer Id"].astype(str) + ")"

    grouped["Value Tier"] = "Loss-Making"
    positive = grouped[grouped["Profit"] > 0]
    if len(positive) >= 3:
        low_cut, high_cut = positive["Profit"].quantile([1 / 3, 2 / 3])
        grouped.loc[grouped["Profit"] > 0, "Value Tier"] = pd.cut(
            grouped.loc[grouped["Profit"] > 0, "Profit"],
            bins=[-float("inf"), low_cut, high_cut, float("inf")],
            labels=["Low Value", "Medium Value", "High Value"],
        )
    elif len(positive):
        # too few profitable customers in this filtered slice for 3 tiers - label them all High Value
        grouped.loc[grouped["Profit"] > 0, "Value Tier"] = "High Value"

    return grouped.sort_values("Profit", ascending=False)


def category_market_margin(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Category x Market pivot of margin %, for the heatmap. Limited to the
    top_n categories by total revenue so the heatmap stays readable instead
    of trying to show all 50 categories at once."""
    if "Category Name" not in df.columns or "Market" not in df.columns or REVENUE_COL not in df.columns or PROFIT_COL not in df.columns:
        return pd.DataFrame()
    grouped = df.groupby(["Category Name", "Market"]).agg(
        Revenue=(REVENUE_COL, "sum"),
        Profit=(PROFIT_COL, "sum"),
    ).reset_index()
    grouped["Margin %"] = (grouped["Profit"] / grouped["Revenue"] * 100).where(grouped["Revenue"] != 0)

    top_categories = (
        grouped.groupby("Category Name")["Revenue"].sum().sort_values(ascending=False).head(top_n).index
    )
    grouped = grouped[grouped["Category Name"].isin(top_categories)]

    pivot = grouped.pivot(index="Category Name", columns="Market", values="Margin %")
    pivot = pivot.loc[[c for c in top_categories if c in pivot.index]]  # keep revenue-ranked order
    return pivot


def whatif_discount_margin(df: pd.DataFrame, target_rate_pct: float) -> float | None:
    """A simple, honest 'what-if': looks up the actual historical margin for
    the discount band the chosen rate falls into, rather than fitting a model.
    Returns None if there isn't enough data to answer."""
    band_table = margin_by_discount_band(df)
    if band_table.empty:
        return None
    band_edges = list(zip(DISCOUNT_BAND_BINS[:-1], DISCOUNT_BAND_BINS[1:]))
    target_fraction = target_rate_pct / 100
    for (low, high), label in zip(band_edges, DISCOUNT_BAND_LABELS):
        if low < target_fraction <= high or (low <= 0 and target_fraction <= 0):
            row = band_table[band_table["Discount Band"] == label]
            if not row.empty and pd.notna(row["Margin %"].iloc[0]):
                return float(row["Margin %"].iloc[0])
    return None
