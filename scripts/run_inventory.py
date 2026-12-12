import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.inventory import weekly_demand_table, safety_stock_and_rop

LEAD_TIME_WEEKS = 1       # assumption: supplier delivers in 1 week
MIN_SELLING_WEEKS = 20    # need enough history to trust a product

sales = load_and_clean("data/raw/data.csv")
weekly = weekly_demand_table(sales)

rows = []
for sku in weekly.columns:
    demand = weekly[sku]
    selling_weeks = int((demand > 0).sum())
    if selling_weeks < MIN_SELLING_WEEKS:
        continue
    result = safety_stock_and_rop(demand, lead_time=LEAD_TIME_WEEKS)
    result["sku"] = sku
    result["selling_weeks"] = selling_weeks
    rows.append(result)

table = pd.DataFrame(rows).set_index("sku")
table["volatility"] = table["std_demand"] / table["avg_demand"]
table["demand_type"] = pd.cut(
    table["volatility"],
    bins=[0, 1, 2, float("inf")],
    labels=["steady", "variable", "erratic"],
)
table = table.round(1)

print("products analysed:", len(table))
print("\n--- three products we know ---")
print(table.loc[["85123A", "22197", "84077"]])

print("\n--- how many of each type ---")
print(table["demand_type"].value_counts())

print("\n--- averages per type ---")
print(table.groupby("demand_type", observed=True)[
      ["avg_demand", "safety_stock", "reorder_point"]].mean().round(1))

table.to_csv("outputs/inventory_params.csv")
print("\nsaved outputs/inventory_params.csv")
