"""Charts drawn into memory, so a web page can serve them without saving files."""
from io import BytesIO

import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from ecom.engine import products_for_revenue_share

BLUE, ORANGE = "#257de0", "#f47230"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def fig_to_png(fig):
    """Turn a finished figure into PNG bytes, held in memory."""
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=150)
    return buffer.getvalue()


def _tidy(ax):
    """Light grid, no top/right border, muted ticks."""
    ax.grid(axis="y", color=GRID, linewidth=1)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, length=0)


def demand_chart(demand, sku):
    """Weekly demand for one product, with its average, normal range and 4-week average."""
    avg = demand.mean()
    std = demand.std()
    rolling = demand.rolling(window=4).mean()

    fig = Figure(figsize=(10, 5))
    ax = fig.subplots()

    ax.fill_between(demand.index, max(avg - std, 0), avg + std,
                    color=BLUE, alpha=0.12, linewidth=0)
    ax.axhline(avg, color=MUTED, linestyle="--",
               linewidth=1, label="Year average")
    ax.plot(demand.index, demand.values, color=BLUE,
            linewidth=2, label="Weekly demand")
    ax.plot(rolling.index, rolling.values, color=ORANGE, linewidth=2,
            label="4-week rolling average")
    ax.legend(frameon=True, facecolor="white", edgecolor="none",
              framealpha=1, loc="upper left", labelcolor=MUTED)
    ax.set_title(
        f"Weekly demand for product {sku}", loc="left", color=INK, fontsize=14)
    ax.set_ylabel("Units sold per week", color=MUTED)
    ax.set_xlabel(
        "Week ending  (shaded band = average ± 1 standard deviation)", color=MUTED)
    ax.set_ylim(bottom=0)
    _tidy(ax)

    fig.autofmt_xdate()
    fig.tight_layout()
    return fig_to_png(fig)


def cohort_heatmap(retention):
    """Heatmap of cohort retention. Rows = first-order month, columns = months since."""
    heat = retention.drop(
        columns=0)          # month 0 is always 100%, it would swamp the colours
    heat.index = heat.index.astype(str)

    cmap = LinearSegmentedColormap.from_list("blues", ["#cce3fd", "#0e3d7e"])
    # grey = month hasn't happened yet
    cmap = cmap.with_extremes(bad="#f2f2f2")

    fig = Figure(figsize=(11, 6))
    ax = fig.subplots()
    im = ax.imshow(np.ma.masked_invalid(heat.to_numpy()), cmap=cmap,
                   vmin=0, vmax=0.5, aspect="auto")

    ax.set_xticks(range(heat.shape[1]))
    ax.set_xticklabels(heat.columns, color=MUTED)
    ax.set_yticks(range(heat.shape[0]))
    ax.set_yticklabels(heat.index, color=MUTED)

    for i in range(heat.shape[0]):
        for j in range(heat.shape[1]):
            value = heat.iat[i, j]
            if pd.notna(value):
                ax.text(j, i, f"{value:.0%}", ha="center", va="center", fontsize=8,
                        color="white" if value > 0.3 else INK)

    ax.set_title("Cohort retention: share of each month's new customers who come back",
                 loc="left", color=INK, fontsize=14)
    ax.set_xlabel("Months since first order", color=MUTED)
    ax.set_ylabel("First-order month", color=MUTED)
    ax.tick_params(length=0)
    for side in ax.spines.values():
        side.set_visible(False)

    cbar = fig.colorbar(im, ax=ax, format="{x:.0%}")
    cbar.outline.set_visible(False)
    cbar.ax.tick_params(colors=MUTED, length=0)
    cbar.set_label("Share of cohort still buying", color=MUTED)

    fig.tight_layout()
    return fig_to_png(fig)


def pareto_chart(sales):
    """Cumulative share of revenue as products are added, best sellers first."""
    revenue = sales.groupby(
        "sku")["revenue"].sum().sort_values(ascending=False)
    cumulative = revenue.cumsum() / revenue.sum()

    n80, n_products = products_for_revenue_share(sales, 0.8)
    share80 = n80 / n_products * 100

    x = np.arange(1, n_products + 1) / n_products * \
        100      # % of products, best first
    y = cumulative.to_numpy() * 100

    fig = Figure(figsize=(10, 5.5))
    ax = fig.subplots()
    ax.plot(x, y, color=BLUE, linewidth=2)
    ax.axhline(80, color=MUTED, linestyle="--", linewidth=1)
    ax.plot([share80, share80], [0, 80],
            color=MUTED, linestyle="--", linewidth=1)
    ax.annotate(f"{share80:.0f}% of products\nmake 80% of revenue",
                xy=(share80, 80), xytext=(share80 + 12, 62),
                arrowprops=dict(arrowstyle="-", color=MUTED), color=INK)

    ax.set_title("Revenue is concentrated in a minority of products",
                 loc="left", color=INK, fontsize=14)
    ax.set_xlabel(
        "Products, ranked by revenue (% of all products)", color=MUTED)
    ax.set_ylabel("Cumulative share of revenue (%)", color=MUTED)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    _tidy(ax)

    fig.tight_layout()
    return fig_to_png(fig)


def backtest_chart(summary):
    """Fill rate against yearly holding cost: fixed-buffer rules vs the dynamic policy."""
    static = summary[summary["kind"] == "static"]
    dyn = summary[summary["kind"] == "dynamic"].iloc[0]

    fig = Figure(figsize=(10, 5))
    ax = fig.subplots()

    ax.plot(static["holding_cost"] / 1000, static["fill_rate"] * 100,
            color="#666666", linewidth=2, marker="o", markersize=7,
            label="Fixed buffer rules (0 to 6 weeks)")
    for weeks, (_, r) in enumerate(static.iterrows()):
        ax.annotate(f"+{weeks}w", (r["holding_cost"] / 1000, r["fill_rate"] * 100),
                    textcoords="offset points", xytext=(0, -16),
                    ha="center", fontsize=9, color="#666666")

    ax.plot(dyn["holding_cost"] / 1000, dyn["fill_rate"] * 100,
            linestyle="none", marker="o", markersize=12, color="#257de0",
            markeredgecolor="white", markeredgewidth=2,
            label="Dynamic policy (this system)")

    ax.set_title("Demand supplied from stock vs. holding cost", loc="left")
    ax.set_xlabel("Yearly holding cost (£ thousands)")
    ax.set_ylabel("Demand supplied from stock (%)")
    ax.set_ylim(0, 100)
    ax.grid(color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False, loc="lower right")
    return fig_to_png(fig)
