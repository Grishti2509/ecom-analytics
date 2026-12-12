"""The inventory engine: from a cleaned sales table to a reorder table."""
import numpy as np
import pandas as pd

from ecom.backtest import START, dynamic_policy, next_week_targets, simulate
from ecom.inventory import weekly_demand_table


def abc_classes(sales):
    """Label each product A (first 80% of revenue), B (next 15%) or C (last 5%)."""
    revenue = sales.groupby(
        "sku")["revenue"].sum().sort_values(ascending=False)
    share_before = (revenue.cumsum() / revenue.sum()).shift(1, fill_value=0.0)
    abc = pd.Series("C", index=revenue.index)
    abc[share_before < 0.95] = "B"
    abc[share_before < 0.80] = "A"
    return abc


def build_reorder_table(sales, lead_time=1, service_level=0.98, window=8,
                        use_median=True, min_selling_weeks=20):
    """One row per product: simulated stock, reorder point, flag, order quantity."""
    weekly = weekly_demand_table(sales)
    selling_weeks = (weekly > 0).sum()
    weekly = weekly[selling_weeks[selling_weeks >= min_selling_weeks].index]

    revenue = sales.groupby("sku")["revenue"].sum()
    abc = abc_classes(sales)
    settings = {"service_level": service_level,
                "window": window, "use_median": use_median}

    rows = []
    for sku in weekly.columns:
        demand = weekly[sku]

        rop, order_up_to = dynamic_policy(
            demand, lead_time=lead_time, **settings)
        r = simulate(demand.iloc[START:], rop[START:],
                     order_up_to[START:], lead_time=lead_time)
        position = r["end_stock"] + r["end_on_order"]

        forecast, next_rop, next_order_up_to = next_week_targets(
            demand, lead_time=lead_time, **settings)
        cover_weeks = r["end_stock"] / forecast if forecast > 0 else np.inf

        if position <= next_rop:
            flag, order_qty = "Reorder now", next_order_up_to - position
        elif cover_weeks < 1:
            flag, order_qty = "At risk", 0.0
        else:
            flag, order_qty = "OK", 0.0

        rows.append({
            "sku": sku,
            "abc": abc[sku],
            "stock": r["end_stock"],
            "on_order": r["end_on_order"],
            "forecast_week": forecast,
            "reorder_point": next_rop,
            "order_qty": order_qty,
            "cover_weeks": cover_weeks,
            "stockout_date": demand.index[-1] + pd.to_timedelta(cover_weeks * 7, unit="D")
            if np.isfinite(cover_weeks) else pd.NaT,
            "flag": flag,
            "revenue": revenue[sku],
        })
    return pd.DataFrame(rows).set_index("sku")


def products_for_revenue_share(sales, share=0.8):
    """How many products (best sellers first) it takes to reach `share` of revenue."""
    revenue = sales.groupby(
        "sku")["revenue"].sum().sort_values(ascending=False)
    cumulative = revenue.cumsum() / revenue.sum()
    return int((cumulative < share).sum() + 1), len(revenue)
