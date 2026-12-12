import pandas as pd

from ecom.charts import pareto_chart
from ecom.engine import products_for_revenue_share


def make_sales():
    # Four products with revenue 60, 25, 10 and 5 (total 100)
    return pd.DataFrame({"sku": ["A", "B", "C", "D"], "revenue": [60, 25, 10, 5]})


def test_two_products_reach_80_percent_of_revenue():
    needed, total = products_for_revenue_share(make_sales(), 0.8)
    assert (needed, total) == (2, 4)     # 60 + 25 = 85, which is past 80


def test_pareto_chart_returns_a_png():
    assert pareto_chart(make_sales()).startswith(b"\x89PNG")
