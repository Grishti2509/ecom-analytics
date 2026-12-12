import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.inventory import weekly_demand_table

START = 8      # start scoring at week 8 so even the 8-week methods have enough history

sales = load_and_clean("data/raw/data.csv")
weekly = weekly_demand_table(sales)
selling_weeks = (weekly > 0).sum()
weekly = weekly[selling_weeks[selling_weeks >= 20].index]

past = weekly.shift(1)           # each forecast sees only earlier weeks
forecasts = {
    "last_week": past,
    "mean_4": past.rolling(4).mean(),
    "median_4": past.rolling(4).median(),
    "mean_8": past.rolling(8).mean(),
    "median_8": past.rolling(8).median(),
}

mae = pd.DataFrame({
    name: (weekly - f).abs().iloc[START:].mean()
    for name, f in forecasts.items()
})
relative = mae.div(weekly.iloc[START:].mean(), axis=0)

print("--- typical error as a share of average demand (median across products) ---")
print(relative.median().round(3))

print("\n--- how many products each method wins on ---")
print(mae.idxmin(axis=1).value_counts())

# Check the two problem products from Step 39
for sku in ["23084", "22197"]:
    print(f"\n{sku}: last 4 weeks = {weekly[sku].iloc[-4:].round().tolist()}")
    print(
        f"   mean of last 4 = {weekly[sku].iloc[-4:].mean():.0f}   median of last 4 = {weekly[sku].iloc[-4:].median():.0f}")
