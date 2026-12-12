import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.engine import build_reorder_table

sales = load_and_clean("data/raw/data.csv")
table = build_reorder_table(sales)

pd.set_option("display.width", 220)
print(pd.crosstab(table["abc"], table["flag"]))

print("\n--- 10 biggest A products needing action ---")
action = table[(table["abc"] == "A") & (table["flag"] != "OK")]
print(action.sort_values("revenue", ascending=False).head(10)[
    ["stock", "on_order", "forecast_week", "reorder_point",
        "order_qty", "cover_weeks", "flag"]
].round(1))

table.to_csv("outputs/reorder_table.csv")
