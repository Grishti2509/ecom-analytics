import numpy as np
import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.inventory import weekly_demand_table
from ecom.backtest import START, dynamic_policy, simulate, next_week_targets

LEAD_TIME = 1

sales = load_and_clean("data/raw/data.csv")
weekly = weekly_demand_table(sales)
selling_weeks = (weekly > 0).sum()
weekly = weekly[selling_weeks[selling_weeks >= 20].index]
revenue = sales.groupby("sku")["revenue"].sum()

rows = []
for sku in weekly.columns:
    demand = weekly[sku]

    # Replay history to get today's (simulated) stock position
    rop, order_up_to = dynamic_policy(demand, lead_time=LEAD_TIME)
    r = simulate(demand.iloc[START:], rop[START:],
                 order_up_to[START:], lead_time=LEAD_TIME)
    position = r["end_stock"] + r["end_on_order"]

    forecast, next_rop, next_order_up_to = next_week_targets(
        demand, lead_time=LEAD_TIME)
    cover_weeks = r["end_stock"] / forecast if forecast > 0 else np.inf

    if position <= next_rop:
        flag = "Reorder now"
        order_qty = next_order_up_to - position
    elif cover_weeks < 1:
        flag, order_qty = "At risk", 0.0
    else:
        flag, order_qty = "OK", 0.0

    rows.append({
        "sku": sku,
        "stock": r["end_stock"],
        "on_order": r["end_on_order"],
        "forecast_week": forecast,
        "reorder_point": next_rop,
        "order_qty": order_qty,
        "cover_weeks": cover_weeks,
        "stockout_date": demand.index[-1] + pd.to_timedelta(cover_weeks * 7, unit="D")
        if np.isfinite(cover_weeks) else pd.NaT,
        "flag": flag,
        "revenue": revenue[sku],
    })

table = pd.DataFrame(rows).set_index("sku")

pd.set_option("display.width", 220)
print(table["flag"].value_counts())
print("\n--- 10 biggest products that need action ---")
action = table[table["flag"] != "OK"].sort_values("revenue", ascending=False)
print(action.head(10)[["stock", "on_order", "forecast_week", "reorder_point",
                       "order_qty", "cover_weeks", "flag"]].round(1))

table.to_csv("outputs/reorder_flags.csv")
