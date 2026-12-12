from statistics import NormalDist
import numpy as np
import pandas as pd

sales = pd.read_csv("data/processed/sales_clean.csv",
                    parse_dates=["order_date"], dtype={"invoice_no": str})

# Strip the time of day, so we have just the date
sales["day"] = sales["order_date"].dt.normalize()

# Pick one product: the top seller from last step
one = sales[sales["sku"] == "85123A"]

# Units sold per day (only days that had a sale)
daily = one.groupby("day")["quantity"].sum()
print("days with sales:", len(daily))

# Build a calendar with EVERY day, and fill missing days with 0
all_days = pd.date_range(sales["day"].min(), sales["day"].max(), freq="D")
daily = daily.reindex(all_days, fill_value=0)

print("total days in calendar:", len(daily))
print("days with zero sales:", (daily == 0).sum())
print("average units per day:", daily.mean())
print("std dev of units per day:", daily.std())

# Which weekday sells the most?
print("\n--- units by weekday ---")
print(daily.groupby(daily.index.day_name()).sum())

# ---- Step 13: outliers and trading days ----
print("\n--- 10 biggest days ---")
print(daily.sort_values(ascending=False).head(10))
print("median units per day:", daily.median())

# Keep only trading days (Saturday = 5 in Pandas, so drop it)
trading = daily[daily.index.dayofweek != 5]
print("\ntrading days:", len(trading))
print("mean (trading days):", trading.mean())
print("std (trading days):", trading.std())

# Same, but with the 3 biggest days removed
trimmed = trading.drop(trading.nlargest(3).index)
print("\nmean (without top 3 days):", trimmed.mean())
print("std (without top 3 days):", trimmed.std())

# ---- Step 14: NumPy and safety stock ----

demand = trading.to_numpy()          # Pandas Series -> NumPy array
print("\ntype:", type(demand), "| shape:", demand.shape)

print("mean:", np.mean(demand))
print("std:", np.std(demand, ddof=1))
print("median:", np.median(demand))

# Cap extreme days at the 99th percentile
cap = np.percentile(demand, 99)
capped = np.clip(demand, None, cap)
print("\n99th percentile cap:", cap)
print("mean (capped):", capped.mean())
print("std (capped):", capped.std(ddof=1))

# Safety stock and reorder point
LEAD_TIME = 7                        # days (an assumption for now)
z = NormalDist().inv_cdf(0.95)       # z-score for 95% service level
d_bar = capped.mean()
sigma_d = capped.std(ddof=1)

safety_stock = z * sigma_d * np.sqrt(LEAD_TIME)
reorder_point = d_bar * LEAD_TIME + safety_stock
print("\nz for 95%:", z)
print("safety stock:", round(safety_stock))
print("reorder point:", round(reorder_point))
