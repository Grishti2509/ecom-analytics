import numpy as np
import pandas as pd
from statistics import NormalDist
from ecom.cleaning import load_and_clean
from ecom.inventory import weekly_demand_table

LEAD_TIME_WEEKS = 1
Z = NormalDist().inv_cdf(0.95)          # 95% service level

sales = load_and_clean("data/raw/data.csv")
weekly = weekly_demand_table(sales)
selling_weeks = (weekly > 0).sum()
weekly = weekly[selling_weeks[selling_weeks >= 20].index]

# 4-week rolling forecast, made from past weeks only
forecast = weekly.shift(1).rolling(4).mean()
errors = (weekly - forecast).iloc[4:]     # actual minus forecast, per week

table = pd.DataFrame({
    # average of the latest 4 weeks
    "next_week_forecast": weekly.iloc[-4:].mean(),
    "error_std": errors.std(),
})
table["safety_stock"] = Z * table["error_std"] * np.sqrt(LEAD_TIME_WEEKS)
table["reorder_point"] = table["next_week_forecast"] * \
    LEAD_TIME_WEEKS + table["safety_stock"]

# Compare with the old static version saved in Step 23
old = pd.read_csv("outputs/inventory_params.csv",
                  index_col="sku", dtype={"sku": str})
table["old_reorder_point"] = old["reorder_point"]
table["change_pct"] = (table["reorder_point"] /
                       table["old_reorder_point"] - 1) * 100

print(table.loc[["85123A", "22197", "84077"]].round(1))
print("\n--- % change in reorder point, all products ---")
print(table["change_pct"].describe().round(1))
