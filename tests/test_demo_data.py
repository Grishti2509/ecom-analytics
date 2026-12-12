import pandas as pd

from ecom.cleaning import load_and_clean
from ecom.demo_data import make_demo_orders

RAW_COLUMNS = ["InvoiceNo", "StockCode", "Description", "Quantity",
               "InvoiceDate", "UnitPrice", "CustomerID", "Country"]
SMALL = {"n_customers": 40, "n_skus": 30, "n_guest_orders": 60}


def test_demo_data_has_the_raw_columns():
    assert list(make_demo_orders(**SMALL).columns) == RAW_COLUMNS


def test_demo_data_is_the_same_every_time():
    pd.testing.assert_frame_equal(
        make_demo_orders(**SMALL), make_demo_orders(**SMALL))


def test_demo_data_survives_the_cleaning_pipeline(tmp_path):
    path = tmp_path / "demo.csv"
    make_demo_orders(**SMALL).to_csv(path, index=False)
    sales = load_and_clean(path)
    assert len(sales) > 0
    assert (sales["quantity"] > 0).all()
    # the shop never trades on Saturday
    assert (sales["order_date"].dt.day_of_week != 5).all()
