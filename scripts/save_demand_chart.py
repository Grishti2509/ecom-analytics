from ecom.cleaning import load_and_clean
from ecom.inventory import weekly_demand_table
from ecom.charts import demand_chart

sales = load_and_clean("data/raw/data.csv")
demand = weekly_demand_table(sales)["85123A"]

png = demand_chart(demand, "85123A")          # PNG bytes, no file, no window

with open("outputs/demand_85123A.png", "wb") as f:
    f.write(png)
print(len(png), "bytes")
