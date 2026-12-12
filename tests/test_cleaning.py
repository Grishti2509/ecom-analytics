import pytest

from ecom.cleaning import load_and_clean

RAW = """InvoiceNo,StockCode,Description,Quantity,InvoiceDate,UnitPrice,CustomerID,Country
1001,85123A,LANTERN,6,12/1/2010 8:26,2.55,17850,United Kingdom
1002,22423,CAKE STAND,2,12/1/2010 9:00,10.00,12346,United Kingdom
C1003,22423,CAKE STAND,-2,12/1/2010 9:30,10.00,12346,United Kingdom
1004,POST,POSTAGE,1,12/1/2010 10:00,18.00,17850,United Kingdom
1005,85123A,LANTERN,-5,12/2/2010 10:00,0.00,,United Kingdom
1001,85123A,LANTERN,6,12/1/2010 8:26,2.55,17850,United Kingdom
"""


@pytest.fixture
def sales(tmp_path):
    path = tmp_path / "orders.csv"
    path.write_text(RAW)
    return load_and_clean(path)


def test_removes_duplicates_cancelled_and_non_product_rows(sales):
    # Only the first order should survive: the duplicate, the cancelled sale,
    # the postage line and the stock adjustment must all be gone.
    assert list(sales["invoice_no"]) == ["1001"]


def test_revenue_is_quantity_times_price(sales):
    assert sales.loc[0, "revenue"] == pytest.approx(6 * 2.55)


def test_customer_id_is_a_whole_number(sales):
    assert sales.loc[0, "customer_id"] == 17850
