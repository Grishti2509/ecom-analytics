import pandas as pd

sales = pd.read_csv("data/processed/sales_clean.csv",
                    parse_dates=["order_date"], dtype={"invoice_no": str})

print("unique SKUs:", sales["sku"].nunique())
print("unique customers:", sales["customer_id"].nunique())
print("total revenue:", sales["revenue"].sum())

# Top 10 products by revenue
top = sales.groupby("sku")["revenue"].sum(
).sort_values(ascending=False).head(10)
print("\n--- top 10 SKUs by revenue ---")
print(top)

# Revenue per month
monthly = sales.groupby(sales["order_date"].dt.to_period("M"))["revenue"].sum()
print("\n--- revenue per month ---")
print(monthly)

# Codes that don't look like real products (real ones start with 5 digits)
non_product = sales[~sales["sku"].str.match(r"^\d{5}")]
print("\n--- non-product codes ---")
print(non_product["sku"].value_counts())
