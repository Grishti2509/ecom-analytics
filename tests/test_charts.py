import pandas as pd

from ecom.charts import demand_chart


def test_demand_chart_returns_a_png():
    weeks = pd.date_range("2011-01-02", periods=20, freq="W")
    demand = pd.Series(range(100, 120), index=weeks)
    png = demand_chart(demand, "TEST")
    assert png.startswith(b"\x89PNG")
    assert len(png) > 1000
