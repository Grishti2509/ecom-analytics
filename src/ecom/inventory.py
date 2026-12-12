"""Demand series, safety stock and reorder point calculations."""
import numpy as np
import pandas as pd
from statistics import NormalDist

SATURDAY = 5


def daily_demand(sales, sku):
    """Units sold per trading day for one SKU (days with no sales count as 0)."""
    all_days = sales["order_date"].dt.normalize()
    calendar = pd.date_range(all_days.min(), all_days.max(), freq="D")
    calendar = calendar[calendar.day_of_week != SATURDAY]

    one = sales[sales["sku"] == sku]
    daily = one.groupby(one["order_date"].dt.normalize())["quantity"].sum()
    return daily.reindex(calendar, fill_value=0)


def safety_stock_and_rop(demand, lead_time=7, service_level=0.95, cap_percentile=99):
    """Return average, std, safety stock and reorder point for a demand series."""
    values = np.asarray(demand, dtype=float)
    selling_days = values[values > 0]            # only days that had sales

    if selling_days.size == 0:                   # product never sold
        return {"avg_daily": 0.0, "std_daily": 0.0,
                "safety_stock": 0.0, "reorder_point": 0.0}

    cap = np.percentile(selling_days, cap_percentile)
    capped = np.clip(values, None, cap)

    d_bar = capped.mean()
    sigma_d = capped.std(ddof=1)
    z = NormalDist().inv_cdf(service_level)

    safety = z * sigma_d * np.sqrt(lead_time)
    rop = d_bar * lead_time + safety
    return {
        "avg_demand": d_bar,
        "std_demand": sigma_d,
        "safety_stock": safety,
        "reorder_point": rop,
    }


def daily_demand_table(sales):
    """Units sold per trading day for EVERY SKU: rows = days, columns = SKUs."""
    day = sales["order_date"].dt.normalize()
    calendar = pd.date_range(day.min(), day.max(), freq="D")
    calendar = calendar[calendar.day_of_week != SATURDAY]

    table = sales.groupby([day, sales["sku"]])[
        "quantity"].sum().unstack(fill_value=0)
    return table.reindex(calendar, fill_value=0)


def weekly_demand_table(sales):
    """Units sold per full week for every SKU: rows = weeks, columns = SKUs."""
    daily = daily_demand_table(sales)
    weekly = daily.resample("W").sum()
    return weekly.iloc[1:-1]          # drop the partial first and last weeks
