import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.inventory import weekly_demand_table

SKU = "85123A"

sales = load_and_clean("data/raw/data.csv")
demand = weekly_demand_table(sales)[SKU]

df = pd.DataFrame({"demand": demand})

# Each forecast for week t uses ONLY weeks before t, which is why we shift(1)
df["last_week"] = df["demand"].shift(1)
df["rolling_4"] = df["demand"].shift(1).rolling(4).mean()
df["running_avg"] = df["demand"].shift(1).expanding().mean()

print(df.head(8))

# Only compare weeks where every method has a forecast
test = df.dropna()
print("\nweeks compared:", len(test))

# Mean Absolute Error: on average, how many units was each method off by?
for method in ["last_week", "rolling_4", "running_avg"]:
    mae = (test["demand"] - test[method]).abs().mean()
    print(f"{method:12s} average error: {mae:.1f} units")
