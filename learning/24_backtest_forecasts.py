import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.inventory import weekly_demand_table
from ecom.backtest import START, dynamic_policy, simulate

LEAD_TIME = 1
HOLDING_RATE = 0.20

sales = load_and_clean("data/raw/data.csv")
weekly = weekly_demand_table(sales)
selling_weeks = (weekly > 0).sum()
weekly = weekly[selling_weeks[selling_weeks >= 20].index]
price = sales.groupby("sku")["unit_price"].median()


def run(**settings):
    """Backtest a dynamic policy on every product. Returns (holding cost, fill rate, lost sales)."""
    total_demand = total_short = stock_value = lost_sales = 0.0
    for sku in weekly.columns:
        demand = weekly[sku]
        rop, order_up_to = dynamic_policy(
            demand, lead_time=LEAD_TIME, **settings)
        r = simulate(demand.iloc[START:], rop[START:],
                     order_up_to[START:], lead_time=LEAD_TIME)
        d = demand.iloc[START:].sum()
        short = (1 - r["fill_rate"]) * d
        total_demand += d
        total_short += short
        stock_value += r["avg_stock"] * price[sku]
        lost_sales += short * price[sku]
    return stock_value * HOLDING_RATE, 1 - total_short / total_demand, lost_sales


METHODS = [
    ("mean_4", {"window": 4, "use_median": False}),
    ("median_8", {"window": 8, "use_median": True}),
]

rows = []
for service_level in [0.85, 0.90, 0.95, 0.98]:
    for label, method in METHODS:
        cost, fill, lost = run(service_level=service_level, **method)
        rows.append({"forecast": label, "service_level": service_level,
                     "holding_cost": cost, "fill_rate": fill, "lost_sales": lost})

pd.set_option("display.width", 200)
print(pd.DataFrame(rows).round(2).to_string(index=False))
