import pandas as pd
from ecom.cleaning import load_and_clean

sales = load_and_clean("data/raw/data.csv")

# Only rows where we know the customer
known = sales.dropna(subset=["customer_id"])
print("rows with a customer:", len(known), "of", len(sales))

# "Today" = the day after the last order in the data
snapshot = known["order_date"].max().normalize() + pd.Timedelta(days=1)

# One row per customer
rfm = known.groupby("customer_id").agg(
    last_order=("order_date", "max"),
    frequency=("invoice_no", "nunique"),
    monetary=("revenue", "sum"),
)
rfm["recency_days"] = (snapshot - rfm["last_order"]).dt.days

print("\ncustomers:", len(rfm))
print(rfm[["recency_days", "frequency", "monetary"]].describe().round(1))

print("\n--- top 5 customers by spend ---")
print(rfm.sort_values("monetary", ascending=False).head(5))

top10 = rfm["monetary"].nlargest(len(rfm) // 10).sum() / rfm["monetary"].sum()
print("\nshare of revenue from the top 10% of customers:", round(top10, 2))
