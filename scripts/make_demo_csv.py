from pathlib import Path

from ecom.demo_data import make_demo_orders

Path("data/demo").mkdir(parents=True, exist_ok=True)
df = make_demo_orders()
df.to_csv("data/demo/demo_orders.csv", index=False)
print(len(df), "rows saved to data/demo/demo_orders.csv")
