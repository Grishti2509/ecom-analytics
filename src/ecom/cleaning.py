"""Load and clean the raw order log."""
import pandas as pd

COLUMN_NAMES = {
    "InvoiceNo": "invoice_no",
    "StockCode": "sku",
    "Description": "description",
    "Quantity": "quantity",
    "InvoiceDate": "order_date",
    "UnitPrice": "unit_price",
    "CustomerID": "customer_id",
    "Country": "country",
}


def load_and_clean(path):
    """Read the raw CSV and return a table of valid product sales."""
    df = pd.read_csv(path, encoding="ISO-8859-1", dtype={"InvoiceNo": str})
    df = df.rename(columns=COLUMN_NAMES)
    df = df.drop_duplicates()
    df["order_date"] = pd.to_datetime(
        df["order_date"], format="%m/%d/%Y %H:%M")
    df["sku"] = df["sku"].str.strip().str.upper()

    is_cancel = df["invoice_no"].str.startswith("C")
    sales = df[~is_cancel]
    sales = sales[(sales["quantity"] > 0) & (sales["unit_price"] > 0)]
    sales = sales[sales["sku"].str.match(r"^\d{5}")].copy()

    sales["revenue"] = sales["quantity"] * sales["unit_price"]
    sales["customer_id"] = sales["customer_id"].astype("Int64")
    return sales.reset_index(drop=True)
