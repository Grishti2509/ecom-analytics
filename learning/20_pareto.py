import numpy as np
import matplotlib.pyplot as plt
from ecom.cleaning import load_and_clean

BLUE, INK, MUTED, GRID = "#257de0", "#191919", "#666666", "#e6e6e6"

sales = load_and_clean("data/raw/data.csv")

# Revenue per product, biggest first, then the running total as a share of everything
revenue = sales.groupby("sku")["revenue"].sum().sort_values(ascending=False)
cumulative = revenue.cumsum() / revenue.sum()

n_products = len(revenue)
# how many products it takes to reach 80%
n80 = int((cumulative < 0.8).sum() + 1)
share80 = n80 / n_products * 100
print(f"{n80} of {n_products} products ({share80:.0f}%) make 80% of revenue")
print(
    f"top 10% of products make {cumulative.iloc[n_products // 10] * 100:.0f}% of revenue")

x = np.arange(1, n_products + 1) / n_products * \
    100   # % of products, best first
y = cumulative.to_numpy() * 100

fig, ax = plt.subplots(figsize=(10, 5.5))
ax.plot(x, y, color=BLUE, linewidth=2)
ax.axhline(80, color=MUTED, linestyle="--", linewidth=1)
ax.plot([share80, share80], [0, 80], color=MUTED, linestyle="--", linewidth=1)

ax.annotate(f"{share80:.0f}% of products\nmake 80% of revenue",
            xy=(share80, 80), xytext=(share80 + 12, 62),
            arrowprops=dict(arrowstyle="-", color=MUTED), color=INK)

ax.set_title("Revenue is concentrated in a minority of products",
             loc="left", color=INK, fontsize=14)
ax.set_xlabel("Products, ranked by revenue (% of all products)", color=MUTED)
ax.set_ylabel("Cumulative share of revenue (%)", color=MUTED)
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.grid(color=GRID, linewidth=1)
ax.set_axisbelow(True)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color(GRID)
ax.tick_params(colors=MUTED, length=0)

fig.tight_layout()
fig.savefig("outputs/pareto_products.png", dpi=150)
plt.show()
