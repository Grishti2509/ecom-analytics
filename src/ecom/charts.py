"""Charts drawn into memory, so a web page can serve them without saving files."""
from io import BytesIO

from matplotlib.figure import Figure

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
    ax.legend(frameon=False, loc="upper left", labelcolor=MUTED)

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
