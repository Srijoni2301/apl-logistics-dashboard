"""
Chart builders for the APL Logistics dashboard, using Plotly so every chart
is interactive - hover over any bar, line or cell to see exact figures.

Color palette: "Teal & Coral" (chosen Day 6, teal swapped in for the original
slate on user feedback). Teal tones carry the regular, steady numbers; coral
is used as the one accent color, reserved for things that deserve a second
look (the Loss-Making customer tier, a low-margin heatmap cell, the
hypothetical side of the what-if comparison). This keeps the meaning of
coral consistent across every chart in the dashboard.

Every function here takes an already-summarized table (built in analysis.py)
and returns a Plotly figure, or None if there isn't enough data to draw one
(e.g. the current filter selection matches zero rows). app.py checks for
None and shows a plain message instead of trying to render an empty chart.
"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

TEMPLATE = "plotly_white"

# --- Teal & Coral palette ---------------------------------------------------
TEAL_DARK = "#115E59"
TEAL_MID = "#0D9488"
TEAL_LIGHT = "#5EEAD4"
CORAL = "#E8755A"
CORAL_LIGHT = "#F2A48E"
CREAM = "#FBEFEC"

# Sequential scale (light-to-dark teal) for "the bigger/better the number,
# the darker the shade" style coloring - e.g. margin on a bar chart.
TEAL_SEQUENTIAL = [TEAL_LIGHT, TEAL_MID, TEAL_DARK]

# Diverging scale for the heatmap: coral flags low margin (needs attention),
# cream sits in the middle, dark teal marks strong margin.
TEAL_CORAL_DIVERGING = [[0.0, CORAL], [0.5, CREAM], [1.0, TEAL_DARK]]

# Fixed colors for the 4 customer value tiers, used everywhere tiers appear.
TIER_COLORS = {
    "High Value": TEAL_DARK,
    "Medium Value": TEAL_MID,
    "Low Value": TEAL_LIGHT,
    "Loss-Making": CORAL,
}


def revenue_profit_trend_chart(yearly_df: pd.DataFrame):
    if yearly_df.empty:
        return None
    long_df = yearly_df.melt(id_vars="Year", value_vars=["Revenue", "Profit"], var_name="Metric", value_name="Amount")
    fig = px.line(
        long_df, x="Year", y="Amount", color="Metric", markers=True,
        title="Revenue & Profit by Year",
        template=TEMPLATE,
        color_discrete_map={"Revenue": TEAL_DARK, "Profit": CORAL},
    )
    fig.update_traces(hovertemplate="%{y:$,.0f}<extra></extra>")
    fig.update_layout(yaxis_title="Amount ($)", xaxis=dict(dtick=1))
    return fig


def margin_by_discount_chart(band_df: pd.DataFrame):
    if band_df.empty:
        return None
    fig = px.bar(
        band_df, x="Discount Band", y="Margin %",
        title="Profit Margin % by Discount Band",
        template=TEMPLATE,
        custom_data=["Revenue", "Profit", "Orders"],
        color_discrete_sequence=[TEAL_DARK],
    )
    fig.update_traces(
        hovertemplate=(
            "Discount band: %{x}<br>Margin: %{y:.2f}%<br>"
            "Revenue: %{customdata[0]:$,.0f}<br>Profit: %{customdata[1]:$,.0f}<br>"
            "Orders: %{customdata[2]:,}<extra></extra>"
        )
    )
    fig.update_layout(yaxis_title="Margin %")
    return fig


def top_products_chart(top_df: pd.DataFrame, title: str = "Top Products by Profit"):
    if top_df.empty:
        return None
    plot_df = top_df.sort_values("Profit", ascending=True)  # ascending so the biggest bar sits at the top
    fig = px.bar(
        plot_df, x="Profit", y="Product Name", orientation="h",
        color="Margin %", color_continuous_scale=TEAL_SEQUENTIAL,
        title=title,
        template=TEMPLATE,
        custom_data=["Revenue", "Margin %"],
    )
    fig.update_traces(
        hovertemplate=(
            "%{y}<br>Profit: %{x:$,.0f}<br>Revenue: %{customdata[0]:$,.0f}<br>"
            "Margin: %{customdata[1]:.2f}%<extra></extra>"
        )
    )
    fig.update_layout(xaxis_title="Profit ($)", yaxis_title="")
    return fig


def profit_by_market_chart(market_df: pd.DataFrame):
    if market_df.empty:
        return None
    fig = px.bar(
        market_df, x="Market", y="Profit", color="Margin %", color_continuous_scale=TEAL_SEQUENTIAL,
        title="Profit by Market",
        template=TEMPLATE,
        custom_data=["Revenue", "Margin %"],
    )
    fig.update_traces(
        hovertemplate=(
            "%{x}<br>Profit: %{y:$,.0f}<br>Revenue: %{customdata[0]:$,.0f}<br>"
            "Margin: %{customdata[1]:.2f}%<extra></extra>"
        )
    )
    fig.update_layout(yaxis_title="Profit ($)")
    return fig


def customer_bar_chart(customer_df: pd.DataFrame, n: int = 15, ascending: bool = False, title: str = "Top Customers by Profit"):
    if customer_df.empty:
        return None
    subset = customer_df.sort_values("Profit", ascending=ascending).head(n)
    subset = subset.sort_values("Profit", ascending=True)  # so the chart reads biggest-at-top either way
    fig = px.bar(
        subset, x="Profit", y="Customer Label", orientation="h",
        color="Value Tier",
        title=title,
        template=TEMPLATE,
        custom_data=["Revenue", "Margin %", "Orders"],
        color_discrete_map=TIER_COLORS,
    )
    fig.update_traces(
        hovertemplate=(
            "%{y}<br>Profit: %{x:$,.0f}<br>Revenue: %{customdata[0]:$,.0f}<br>"
            "Margin: %{customdata[1]:.2f}%<br>Orders: %{customdata[2]:.0f}<extra></extra>"
        )
    )
    fig.update_layout(xaxis_title="Profit ($)", yaxis_title="")
    return fig


def value_tier_chart(customer_df: pd.DataFrame):
    if customer_df.empty:
        return None
    tier_order = ["High Value", "Medium Value", "Low Value", "Loss-Making"]
    counts = customer_df["Value Tier"].value_counts().reindex(tier_order).fillna(0).reset_index()
    counts.columns = ["Value Tier", "Customers"]
    profit_by_tier = customer_df.groupby("Value Tier", observed=True)["Profit"].sum().reindex(tier_order).fillna(0)
    total_profit = profit_by_tier.sum()
    counts["Profit Share %"] = counts["Value Tier"].map(
        lambda t: (profit_by_tier[t] / total_profit * 100) if total_profit else 0
    )
    fig = px.bar(
        counts, x="Value Tier", y="Customers", color="Value Tier",
        title="Customers by Value Tier",
        template=TEMPLATE,
        custom_data=["Profit Share %"],
        category_orders={"Value Tier": tier_order},
        color_discrete_map=TIER_COLORS,
    )
    fig.update_traces(
        hovertemplate="%{x}<br>Customers: %{y:,.0f}<br>Share of total profit: %{customdata[0]:.1f}%<extra></extra>"
    )
    fig.update_layout(showlegend=False, yaxis_title="Number of Customers")
    return fig


def category_market_heatmap(pivot_df: pd.DataFrame):
    """Expects an already-limited pivot (top categories only, see
    analysis.category_market_margin) so the heatmap stays easy to read:
    a handful of rows, big cells, and the exact margin % printed right on
    each cell instead of making people guess from color alone."""
    if pivot_df.empty:
        return None
    fig = px.imshow(
        pivot_df,
        color_continuous_scale=TEAL_CORAL_DIVERGING,
        aspect="auto",
        title="Margin % by Category and Market (Top Categories by Revenue)",
        template=TEMPLATE,
        labels=dict(color="Margin %"),
        text_auto=".1f",
    )
    fig.update_traces(hovertemplate="Category: %{y}<br>Market: %{x}<br>Margin: %{z:.2f}%<extra></extra>")
    fig.update_layout(
        xaxis_title="Market",
        yaxis_title="",
        height=max(350, 70 * len(pivot_df) + 150),
    )
    return fig


def whatif_comparison_chart(current_margin: float, projected_margin: float, target_rate_pct: float):
    if current_margin is None or projected_margin is None:
        return None
    fig = go.Figure(
        data=[
            go.Bar(
                x=["Current Selection", f"At {target_rate_pct:.0f}% Discount"],
                y=[current_margin, projected_margin],
                marker_color=[TEAL_DARK, CORAL],
                text=[f"{current_margin:.2f}%", f"{projected_margin:.2f}%"],
                textposition="outside",
            )
        ]
    )
    fig.update_layout(
        title="Current Margin vs. What-If Margin",
        yaxis_title="Margin %",
        template=TEMPLATE,
        showlegend=False,
    )
    return fig
