import matplotlib.pyplot as plt
from ecom.cleaning import load_and_clean
from ecom.inventory import weekly_demand_table
from ecom.backtest import START, static_policy, dynamic_policy, simulate

LEAD_TIME = 1
HOLDING_RATE = 0.20
BLUE, ORANGE = "#257de0", "#f47230"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

sales = load_and_clean("data/raw/data.csv")
weekly = weekly_demand_table(sales)
selling_weeks = (weekly > 0).sum()
weekly = weekly[selling_weeks[selling_weeks >= 20].index]
price = sales.groupby("sku")["unit_price"].median()


def run(policy, **extra):
    """Backtest one policy on every product. Returns (annual holding cost, fill rate)."""
    total_demand = total_short = stock_value = 0.0
    for sku in weekly.columns:
        demand = weekly[sku]
        rop, order_up_to = policy(demand, lead_time=LEAD_TIME, **extra)
        r = simulate(demand.iloc[START:], rop[START:], order_up_to[START:],
                     lead_time=LEAD_TIME)
        d = demand.iloc[START:].sum()
        total_demand += d
        total_short += (1 - r["fill_rate"]) * d
        stock_value += r["avg_stock"] * price[sku]
    return stock_value * HOLDING_RATE, 1 - total_short / total_demand


static_points = [run(static_policy, extra_weeks=k) for k in range(7)]
dyn_cost, dyn_fill = run(dynamic_policy)

for k, (cost, fill) in enumerate(static_points):
    print(f"static +{k} weeks: cost £{cost:,.0f}  fill rate {fill:.0%}")
print(f"dynamic:        cost £{dyn_cost:,.0f}  fill rate {dyn_fill:.0%}")

# ---- chart ----
fig, ax = plt.subplots(figsize=(10, 6))
sx = [c / 1000 for c, f in static_points]
sy = [f * 100 for c, f in static_points]

ax.plot(sx, sy, color=ORANGE, linewidth=2, marker="o", markersize=8,
        markeredgecolor="white", markeredgewidth=2,
        label="Static rule (labels = extra weeks of buffer)")
for k, (x, y) in enumerate(zip(sx, sy)):
    ax.annotate(f"+{k}", (x, y), xytext=(6, -14),
                textcoords="offset points", color=MUTED, fontsize=9)

ax.scatter([dyn_cost / 1000], [dyn_fill * 100], s=140, color=BLUE,
           edgecolor="white", linewidth=2, zorder=3, label="Dynamic policy")

ax.set_title("More stock buys more reliability: does dynamic buy it more cheaply?",
             loc="left", color=INK, fontsize=14)
ax.set_xlabel("Annual holding cost (£ thousands)", color=MUTED)
ax.set_ylabel("Fill rate (% of demand supplied)", color=MUTED)
ax.set_ylim(0, 100)
ax.grid(color=GRID, linewidth=1)
ax.set_axisbelow(True)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color(GRID)
ax.tick_params(colors=MUTED, length=0)
ax.legend(frameon=False, loc="lower right", labelcolor=MUTED)

fig.tight_layout()
fig.savefig("outputs/tradeoff_curve.png", dpi=150)
plt.show()
