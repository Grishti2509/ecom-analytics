import pandas as pd
import pytest

from ecom.charts import cohort_heatmap
from ecom.customers import cohort_retention


def make_sales(rows):
    return pd.DataFrame({
        "customer_id": pd.array([r[0] for r in rows], dtype="Int64"),
        "order_date": pd.to_datetime([r[1] for r in rows]),
    })


def test_cohort_retention_counts_returning_customers():
    sales = make_sales([
        # customer 1 comes back the next month
        (1, "2011-01-10"), (1, "2011-02-10"),
        (2, "2011-01-15"),                      # customer 2 never comes back
        # last day of March, so March is complete
        (3, "2011-03-31"),
    ])
    retention = cohort_retention(sales)
    jan = retention.loc[pd.Period("2011-01")]
    assert jan[0] == pytest.approx(1.0)
    assert jan[1] == pytest.approx(0.5)


def test_partial_last_month_is_dropped():
    sales = make_sales([
        (1, "2011-01-10"), (1, "2011-02-10"),
        # March ends on the 5th, so it is partial
        (4, "2011-03-05"),
    ])
    retention = cohort_retention(sales)
    assert pd.Period("2011-03") not in retention.index


def test_cohort_heatmap_returns_a_png():
    sales = make_sales([(1, "2011-01-10"), (1, "2011-02-10"), (2, "2011-01-15"),
                        (3, "2011-03-31")])
    png = cohort_heatmap(cohort_retention(sales))
    assert png.startswith(b"\x89PNG")
