import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.inventory import daily_demand_table

sales = load_and_clean("data/raw/data.csv")
daily = daily_demand_table(sales)

# Add up the days into weeks
weekly = daily.resample("W").sum()
weekly = weekly.iloc[1:-1]            # drop the partial first and last weeks
print("weeks:", len(weekly))

# Keep products that sold in at least 20 different weeks
selling_weeks = (weekly > 0).sum()
keep = selling_weeks[selling_weeks >= 20].index
weekly = weekly[keep]

# Volatility = std / mean, for ALL products at once (no loop)
weekly_vol = weekly.std() / weekly.mean()
daily_vol = daily[keep].std() / daily[keep].mean()

compare = pd.DataFrame(
    {"daily_vol": daily_vol, "weekly_vol": weekly_vol}).round(2)
print("products compared:", len(compare))
print(compare.describe())

bins = [0, 1, 2, float("inf")]
labels = ["steady", "variable", "erratic"]
print("\n--- DAILY types ---")
print(pd.cut(compare["daily_vol"], bins=bins, labels=labels).value_counts())
print("\n--- WEEKLY types ---")
print(pd.cut(compare["weekly_vol"], bins=bins, labels=labels).value_counts())
