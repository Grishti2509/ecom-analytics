import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.inventory import weekly_demand_table
from ecom.backtest import START, static_policy, dynamic_policy, simulate

LEAD_TIME = 1
HOLDING_RATE = 0.20      # assumption: holding stock costs 20% of its value per year

POLICIES = [
    ("static +0 weeks", static_policy, {"extra_weeks": 0}),
    ("static +1 week",  static_policy, {"extra_weeks": 1}),
    ("static +2 weeks", static_policy, {"extra_weeks": 2}),
    ("dynamic",         dynamic_policy, {}),
]

sales = load_and_clean("data/raw/data.csv")
weekly = weekly_demand_table(sales)
selling_weeks = (weekly > 0).sum()
weekly = weekly[selling_weeks[selling_weeks >= 20].index]
price = sales.groupby("sku")["unit_price"].median()

rows = []
for sku in weekly.columns:
    demand = weekly[sku]
    for name, policy, extra in POLICIES:
        rop, order_up_to = policy(demand, lead_time=LEAD_TIME, **extra)
        r = simulate(demand.iloc[START:], rop[START:], order_up_to[START:],
                     lead_time=LEAD_TIME)
        r["policy"] = name
        r["demand"] = demand.iloc[START:].sum()
        r["units_short"] = (1 - r["fill_rate"]) * r["demand"]
        r["stock_value"] = r["avg_stock"] * price[sku]
        r["lost_sales"] = r["units_short"] * price[sku]
        rows.append(r)

results = pd.DataFrame(rows)

summary = results.groupby("policy", sort=False).agg(
    stockout_weeks=("stockout_weeks", "sum"),
    demand=("demand", "sum"),
    units_short=("units_short", "sum"),
    stock_value=("stock_value", "sum"),
    lost_sales=("lost_sales", "sum"),
)
summary["fill_rate"] = 1 - summary["units_short"] / summary["demand"]
summary["holding_cost"] = summary["stock_value"] * HOLDING_RATE

pd.set_option("display.width", 200)
print(summary[["stockout_weeks", "fill_rate",
      "holding_cost", "lost_sales"]].round(2))
