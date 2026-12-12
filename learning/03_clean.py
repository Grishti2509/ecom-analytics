import pandas as pd

df = pd.read_csv("data/raw/data.csv", encoding="ISO-8859-1")
print("start:", len(df))

# 1. Friendly column names
df = df.rename(columns={
    "InvoiceNo": "invoice_no",
    "StockCode": "sku",
    "Description": "description",
    "Quantity": "quantity",
    "InvoiceDate": "order_date",
    "UnitPrice": "unit_price",
    "CustomerID": "customer_id",
    "Country": "country",
})

# 2. Remove exact duplicate rows
df = df.drop_duplicates()
print("after removing duplicates:", len(df))

# 3. Turn text dates into real dates
df["order_date"] = pd.to_datetime(df["order_date"], format="%m/%d/%Y %H:%M")

# 4. Tidy SKU codes (spaces, lowercase)
df["sku"] = df["sku"].str.strip().str.upper()

# 5. Split off cancellations
is_cancel = df["invoice_no"].str.startswith("C")
cancellations = df[is_cancel]
sales = df[~is_cancel]
print("cancellations kept aside:", len(cancellations))

# 6. Keep only real sales: positive quantity and positive price
sales = sales[(sales["quantity"] > 0) & (sales["unit_price"] > 0)].copy()
print("valid sales rows:", len(sales))

# 7. Keep only real products: their codes start with 5 digits
sales = sales[sales["sku"].str.match(r"^\d{5}")].copy()
print("after removing non-product codes:", len(sales))

# 8. New column: revenue per row
sales["revenue"] = sales["quantity"] * sales["unit_price"]

# 9. Customer ID as whole number (blanks stay blank)
sales["customer_id"] = sales["customer_id"].astype("Int64")

# 10. Save the cleaned table
sales.to_csv("data/processed/sales_clean.csv", index=False)
print("saved", len(sales), "rows")
print(sales.head())
