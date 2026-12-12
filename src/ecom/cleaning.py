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
    """Read the raw CSV and return a table of valid, non-cancelled product sales."""
    df = pd.read_csv(path, encoding="ISO-8859-1",
                     dtype={"InvoiceNo": str, "StockCode": str})
    df = df.rename(columns=COLUMN_NAMES)
    df = df.drop_duplicates()
    df["order_date"] = pd.to_datetime(
        df["order_date"], format="%m/%d/%Y %H:%M")
    df["sku"] = df["sku"].str.strip().str.upper()
    df["customer_id"] = df["customer_id"].astype("Int64")

    is_cancel = df["invoice_no"].str.startswith("C")
    cancellations = df[is_cancel & df["customer_id"].notna()]

    sales = df[~is_cancel]
    sales = sales[(sales["quantity"] > 0) & (sales["unit_price"] > 0)]
    sales = sales[sales["sku"].str.match(r"^\d{5}")].copy()
    sales = remove_cancelled_sales(sales, cancellations)

    sales["revenue"] = sales["quantity"] * sales["unit_price"]
    return sales.reset_index(drop=True)


def remove_cancelled_sales(sales, cancellations):
    """Drop each sale that has a matching cancellation (same customer, SKU, quantity)."""
    keys = ["customer_id", "sku", "quantity"]

    cancelled = cancellations[keys].copy()
    # -5 becomes 5, so it matches the sale
    cancelled["quantity"] = -cancelled["quantity"]
    # 1st, 2nd, 3rd match of the same kind
    cancelled["n"] = cancelled.groupby(keys).cumcount()
    cancelled["is_cancelled"] = True

    sales = sales.copy()
    sales["n"] = sales.groupby(keys, dropna=False).cumcount()

    merged = sales.merge(cancelled, on=keys + ["n"], how="left")
    kept = merged[merged["is_cancelled"].isna()]
    return kept.drop(columns=["n", "is_cancelled"])
