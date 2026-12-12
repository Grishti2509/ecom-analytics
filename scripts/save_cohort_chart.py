from ecom.cleaning import load_and_clean
from ecom.customers import cohort_retention
from ecom.charts import cohort_heatmap

sales = load_and_clean("data/raw/data.csv")
retention = cohort_retention(sales)
print(retention.round(2).iloc[:, :4])

with open("outputs/cohort_heatmap.png", "wb") as f:
    f.write(cohort_heatmap(retention))
