import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.inventory import weekly_demand_table

sales = load_and_clean("data/raw/data.csv")
weekly = weekly_demand_table(sales)

# Keep products that sold in at least 20 weeks
selling_weeks = (weekly > 0).sum()
weekly = weekly[selling_weeks[selling_weeks >= 20].index]
print("products:", weekly.shape[1], "| weeks:", weekly.shape[0])

# Forecasts for every product at once (past weeks only, hence shift(1))
past = weekly.shift(1)
forecasts = {
    "last_week": past,
    "rolling_4": past.rolling(4).mean(),
    "running_avg": past.expanding().mean(),
}

# Average error per product for each method (skip first 4 weeks: not all methods have a forecast yet)
mae = pd.DataFrame({
    name: (weekly - f).abs().iloc[4:].mean()
    for name, f in forecasts.items()
})

# Error as a share of the product's average demand
relative = mae.div(weekly.iloc[4:].mean(), axis=0)

print("\n--- typical error as a share of average demand (median across products) ---")
print(relative.median().round(2))

print("\n--- how many products each method wins on ---")
print(mae.idxmin(axis=1).value_counts())
