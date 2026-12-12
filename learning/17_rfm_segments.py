import pandas as pd
from ecom.cleaning import load_and_clean
from ecom.customers import rfm_table, add_scores, segment

sales = load_and_clean("data/raw/data.csv")
rfm = add_scores(rfm_table(sales))
rfm["segment"] = rfm.apply(segment, axis=1)

summary = rfm.groupby("segment").agg(
    customers=("monetary", "size"),
    avg_recency=("recency_days", "mean"),
    avg_orders=("frequency", "mean"),
    revenue=("monetary", "sum"),
)
summary["revenue_share"] = summary["revenue"] / summary["revenue"].sum()

pd.set_option("display.width", 200)
print(summary.sort_values("revenue", ascending=False).round(2))
rfm.to_csv("outputs/rfm_segments.csv")
