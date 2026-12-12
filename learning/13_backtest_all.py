import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.inventory import weekly_demand_table
from ecom.backtest import START, static_policy, dynamic_policy, simulate

LEAD_TIME = 1
HOLDING_RATE = 0.20    # assumption: holding stock costs 20% of its value per year

sales = load_and_clean("data/raw/data.csv")
weekly = weekly_demand_table(sales)
selling_weeks = (weekly > 0).sum()
weekly = weekly[selling_weeks[selling_weeks >= 20].index]
# typical price per product
price = sales.groupby("sku")["unit_price"].median()

rows = []
for sku in weekly.columns:
    demand = weekly[sku]
    for name, policy in [("static", static_policy), ("dynamic", dynamic_policy)]:
        rop, order_up_to = policy(demand, lead_time=LEAD_TIME)
        r = simulate(demand.iloc[START:], rop[START:], order_up_to[START:],
                     lead_time=LEAD_TIME)
        r["policy"] = name
        r["sku"] = sku
        r["demand"] = demand.iloc[START:].sum()
        r["avg_stock_value"] = r["avg_stock"] * price[sku]
        rows.append(r)

results = pd.DataFrame(rows)
results["units_short"] = (1 - results["fill_rate"]) * results["demand"]

summary = results.groupby("policy").agg(
    products=("sku", "count"),
    stockout_weeks=("stockout_weeks", "sum"),
    demand=("demand", "sum"),
    units_short=("units_short", "sum"),
    stock_value=("avg_stock_value", "sum"),
)
summary["fill_rate"] = 1 - summary["units_short"] / summary["demand"]
summary["annual_holding_cost"] = summary["stock_value"] * HOLDING_RATE
pd.set_option("display.width", 200)
print(summary.round(2))

# Product by product: how often does dynamic have fewer stockout weeks?
pivot = results.pivot(index="sku", columns="policy", values="stockout_weeks")
print("\nproducts where dynamic had fewer stockout weeks:",
      round((pivot["dynamic"] < pivot["static"]).mean(), 2))
print("products where they tied:", round(
    (pivot["dynamic"] == pivot["static"]).mean(), 2))
print("products where dynamic was worse:", round(
    (pivot["dynamic"] > pivot["static"]).mean(), 2))

results.to_csv("outputs/backtest_results.csv", index=False)
