import pandas as pd
import pytest

from ecom.inventory import safety_stock_and_rop


def test_constant_demand_needs_no_safety_stock():
    demand = pd.Series([10] * 20)
    result = safety_stock_and_rop(demand, lead_time=2)
    assert result["avg_demand"] == pytest.approx(10)
    assert result["safety_stock"] == pytest.approx(0)
    assert result["reorder_point"] == pytest.approx(
        20)   # 10 per period x 2 periods


def test_more_variable_demand_needs_more_safety_stock():
    steady = pd.Series([10, 11, 9, 10] * 5)
    erratic = pd.Series([0, 40, 0, 40] * 5)
    assert (safety_stock_and_rop(erratic)["safety_stock"]
            > safety_stock_and_rop(steady)["safety_stock"])
