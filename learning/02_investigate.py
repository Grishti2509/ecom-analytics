import pandas as pd

df = pd.read_csv("data/raw/data.csv", encoding="ISO-8859-1")

# 1. Cancelled orders: invoice numbers starting with "C"
is_cancel = df["InvoiceNo"].str.startswith("C")
print("cancelled rows:", is_cancel.sum())
print(df[is_cancel].head())

# 2. Negative quantity but NOT a cancellation. What are these?
odd = df[(df["Quantity"] < 0) & ~is_cancel]
print("\nnegative qty, not cancelled:", len(odd))
print(odd.head())

# 3. Rows with price of zero or below
print("\nprice <= 0:", (df["UnitPrice"] <= 0).sum())

# 4. Share of rows with no customer
print("\nmissing CustomerID %:", df["CustomerID"].isna().mean() * 100)

# 5. Date range (convert text to real dates first)
dates = pd.to_datetime(df["InvoiceDate"], format="%m/%d/%Y %H:%M")
print("\nfirst date:", dates.min())
print("last date:", dates.max())
