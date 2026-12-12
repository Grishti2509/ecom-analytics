import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.inventory import daily_demand_table, safety_stock_and_rop

sales = load_and_clean("data/raw/data.csv")
demand_table = daily_demand_table(sales)      # built once, for all products

rows = []
for sku in demand_table.columns:
    demand = demand_table[sku]
    selling_days = int((demand > 0).sum())
    if selling_days < 30:          # not enough history to trust
        continue
    result = safety_stock_and_rop(demand)
    result["sku"] = sku
    result["selling_days"] = selling_days
    rows.append(result)

table = pd.DataFrame(rows).set_index("sku")
table["volatility"] = table["std_daily"] / table["avg_daily"]
table = table.round(1)

print("products analysed:", len(table), "of", sales["sku"].nunique())

print("\n--- 10 highest reorder points ---")
print(table.sort_values("reorder_point", ascending=False).head(10))

print("\n--- 10 most volatile products ---")
print(table.sort_values("volatility", ascending=False).head(10))

table.to_csv("outputs/inventory_params.csv")
print("\nsaved outputs/inventory_params.csv")

# ---- group by predictability ----
table["demand_type"] = pd.cut(
    table["volatility"],
    bins=[0, 1, 2, float("inf")],
    labels=["steady", "variable", "erratic"],
)

print("\n--- how many products of each type ---")
print(table["demand_type"].value_counts())

print("\n--- averages per type ---")
print(table.groupby("demand_type", observed=True)[
      ["avg_daily", "safety_stock", "reorder_point"]].mean().round(1))

table.to_csv("outputs/inventory_params.csv")
