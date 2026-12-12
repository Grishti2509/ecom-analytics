import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.inventory import weekly_demand_table
from ecom.backtest import START, static_policy, dynamic_policy, simulate

SKU = "85123A"
LEAD_TIME = 1

sales = load_and_clean("data/raw/data.csv")
demand = weekly_demand_table(sales)[SKU]

rows = {}
for name, policy in [("static", static_policy), ("dynamic", dynamic_policy)]:
    rop, order_up_to = policy(demand, lead_time=LEAD_TIME)
    rows[name] = simulate(demand.iloc[START:], rop[START:], order_up_to[START:],
                          lead_time=LEAD_TIME)

print("weeks simulated:", len(demand) - START)
print(pd.DataFrame(rows).T.round(2))
