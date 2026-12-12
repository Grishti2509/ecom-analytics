import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.inventory import daily_demand, safety_stock_and_rop

sales = load_and_clean("data/raw/data.csv")

# The 10 products with the most revenue
top_skus = sales.groupby("sku")["revenue"].sum(
).sort_values(ascending=False).head(10).index

rows = []
for sku in top_skus:
    result = safety_stock_and_rop(daily_demand(sales, sku))
    result["sku"] = sku
    rows.append(result)

table = pd.DataFrame(rows).set_index("sku").round(1)
print(table)
