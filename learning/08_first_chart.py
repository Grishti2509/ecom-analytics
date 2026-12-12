import matplotlib.pyplot as plt
from ecom.cleaning import load_and_clean
from ecom.inventory import weekly_demand_table

SKU = "85123A"
BLUE = "#257de0"
INK = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"

sales = load_and_clean("data/raw/data.csv")
demand = weekly_demand_table(sales)[SKU]
avg = demand.mean()
std = demand.std()

ORANGE = "#f47230"
rolling = demand.rolling(window=4).mean()   # average of the last 4 weeks

# fig is the whole picture, ax is the plotting area inside it
fig, ax = plt.subplots(figsize=(10, 5))

# Shaded band = average +/- one standard deviation
ax.fill_between(demand.index, max(avg - std, 0), avg + std,
                color=BLUE, alpha=0.12, linewidth=0)
# Dashed line = average
ax.axhline(avg, color=MUTED, linestyle="--", linewidth=1, label="Year average")
ax.plot(demand.index, demand.values, color=BLUE,
        linewidth=2, label="Weekly demand")
ax.plot(rolling.index, rolling.values, color=ORANGE,
        linewidth=2, label="4-week rolling average")
ax.legend(frameon=False, loc="upper left", labelcolor=MUTED)

# Titles and labels
ax.set_title(
    f"Weekly demand for product {SKU}", loc="left", color=INK, fontsize=14)
ax.set_ylabel("Units sold per week", color=MUTED)
ax.set_xlabel(
    "Week ending  (shaded band = average ± 1 standard deviation)", color=MUTED)

# Tidy up: start at zero, light grid, no top/right border
ax.set_ylim(bottom=0)
ax.grid(axis="y", color=GRID, linewidth=1)
ax.set_axisbelow(True)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color(GRID)
ax.tick_params(colors=MUTED, length=0)

fig.autofmt_xdate()       # tilt the date labels so they don't overlap
fig.tight_layout()
fig.savefig(f"outputs/{SKU}_weekly_demand.png", dpi=150)
plt.show()
