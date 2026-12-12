import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.engine import build_reorder_table

sales = load_and_clean("data/demo/demo_orders.csv")
print("clean rows:", len(sales), "| products:", sales["sku"].nunique(),
      "| customers:", sales["customer_id"].nunique())

table = build_reorder_table(sales)
print(pd.crosstab(table["abc"], table["flag"]))
