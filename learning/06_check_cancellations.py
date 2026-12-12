import pandas as pd
from ecom.cleaning import load_and_clean

sales = load_and_clean("data/raw/data.csv")
raw = pd.read_csv("data/raw/data.csv", encoding="ISO-8859-1",
                  dtype={"InvoiceNo": str})

for sku in ["23843", "23166"]:
    print(f"\n=== {sku}: biggest sales in the cleaned data ===")
    biggest = sales[sales["sku"] == sku].nlargest(3, "quantity")
    print(biggest[["invoice_no", "order_date",
          "customer_id", "quantity", "unit_price"]])

    print(f"=== {sku}: cancellations in the raw data ===")
    cancel = raw[(raw["StockCode"] == sku) &
                 raw["InvoiceNo"].str.startswith("C")]
    print(cancel[["InvoiceNo", "InvoiceDate",
          "CustomerID", "Quantity", "UnitPrice"]].head(5))
