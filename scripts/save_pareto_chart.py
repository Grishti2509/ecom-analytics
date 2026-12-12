from ecom.cleaning import load_and_clean
from ecom.engine import products_for_revenue_share
from ecom.charts import pareto_chart

sales = load_and_clean("data/raw/data.csv")
needed, total = products_for_revenue_share(sales, 0.8)
print(f"{needed} of {total} products make 80% of revenue")

with open("outputs/pareto_products.png", "wb") as f:
    f.write(pareto_chart(sales))
