"""Weekly inventory simulation to compare reorder policies."""
import numpy as np
from statistics import NormalDist

START = 12   # first week we simulate (the 8-week forecasts need history first)


def static_policy(demand, lead_time=1, extra_weeks=0):
    """Fixed rule set once from the first weeks and never updated. No safety stock."""
    base = demand.iloc[:START].mean()
    rop = np.full(len(demand), base * (lead_time + extra_weeks))
    order_up_to = rop + base
    return rop, order_up_to


def _forecast(demand, window, use_median):
    """Forecast for each week from the `window` weeks before it (past only)."""
    rolling = demand.shift(1).rolling(window)
    return rolling.median() if use_median else rolling.mean()


def dynamic_policy(demand, lead_time=1, service_level=0.95, window=4, use_median=False):
    """Reorder point recalculated every week from the past only."""
    z = NormalDist().inv_cdf(service_level)
    forecast = _forecast(demand, window, use_median)
    errors = demand - forecast
    sigma = errors.shift(1).expanding(min_periods=4).std()
    rop = (forecast * lead_time + z * sigma * np.sqrt(lead_time)).to_numpy()
    order_up_to = rop + forecast.to_numpy()
    return rop, order_up_to


def simulate(demand, rop, order_up_to, lead_time=1):
    """Run the weeks one by one. Returns stockout weeks, fill rate and average stock."""
    demand = np.asarray(demand, dtype=float)
    n = len(demand)
    stock = order_up_to[0]
    on_order = 0.0
    arrivals = np.zeros(n + lead_time + 1)

    stockout_weeks = 0
    units_short = 0.0
    stock_after = np.zeros(n)

    for t in range(n):
        stock += arrivals[t]                 # deliveries due this week
        on_order -= arrivals[t]
        position = stock + on_order          # what we have plus what is coming

        if position <= rop[t]:               # time to reorder
            qty = order_up_to[t] - position
            arrivals[t + lead_time] += qty
            on_order += qty

        if demand[t] > stock:                # customers wanted more than we had
            stockout_weeks += 1
            units_short += demand[t] - stock
            stock = 0.0
        else:
            stock -= demand[t]
        stock_after[t] = stock

    return {
        "stockout_weeks": stockout_weeks,
        "fill_rate": 1 - units_short / demand.sum(),
        "avg_stock": stock_after.mean(),
        "end_stock": stock,
        "end_on_order": on_order,
    }


def next_week_targets(demand, lead_time=1, service_level=0.95, window=4, use_median=False):
    """Forecast, reorder point and order-up-to level for the coming week."""
    z = NormalDist().inv_cdf(service_level)
    forecast = _forecast(demand, window, use_median)
    sigma = (demand - forecast).dropna().std()
    last = demand.iloc[-window:]
    next_forecast = last.median() if use_median else last.mean()
    rop = next_forecast * lead_time + z * sigma * np.sqrt(lead_time)
    return next_forecast, rop, rop + next_forecast
