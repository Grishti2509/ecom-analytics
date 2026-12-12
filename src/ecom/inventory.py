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
    cap = np.percentile(values, cap_percentile)
    capped = np.clip(values, None, cap)

    d_bar = capped.mean()
    sigma_d = capped.std(ddof=1)
    z = NormalDist().inv_cdf(service_level)

    safety = z * sigma_d * np.sqrt(lead_time)
    rop = d_bar * lead_time + safety
    return {
        "avg_daily": d_bar,
        "std_daily": sigma_d,
        "safety_stock": safety,
        "reorder_point": rop,
    }
