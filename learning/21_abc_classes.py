import pandas as pd
from ecom.cleaning import load_and_clean

sales = load_and_clean("data/raw/data.csv")

revenue = sales.groupby("sku")["revenue"].sum().sort_values(ascending=False)
cumulative = revenue.cumsum() / revenue.sum()

# Share of revenue made by the products ranked BEFORE this one
share_before = cumulative.shift(1, fill_value=0.0)

abc = pd.Series("C", index=revenue.index)
abc[share_before < 0.95] = "B"
abc[share_before < 0.80] = "A"        # checked last, so A overrides B

# Bring in the demand types we saved in Step 23
params = pd.read_csv("outputs/inventory_params.csv",
                     index_col="sku", dtype={"sku": str})

table = pd.DataFrame({"abc": abc, "revenue": revenue}).join(
    params[["demand_type"]], how="left")

print("--- products per class ---")
print(table["abc"].value_counts())

print("\n--- share of revenue per class ---")
print((table.groupby("abc")["revenue"].sum() /
      table["revenue"].sum()).round(2))

print("\n--- class vs demand type (number of products) ---")
print(pd.crosstab(table["abc"],
      table["demand_type"].fillna("too little history")))
