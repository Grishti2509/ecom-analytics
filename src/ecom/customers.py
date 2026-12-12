"""Customer analysis: RFM numbers, scores and segments."""
import pandas as pd


def rfm_table(sales):
    """One row per known customer: recency (days), frequency (orders), monetary (spend)."""
    known = sales.dropna(subset=["customer_id"])
    snapshot = known["order_date"].max().normalize() + pd.Timedelta(days=1)

    rfm = known.groupby("customer_id").agg(
        last_order=("order_date", "max"),
        frequency=("invoice_no", "nunique"),
        monetary=("revenue", "sum"),
    )
    rfm["recency_days"] = (snapshot - rfm["last_order"]).dt.days
    return rfm


def add_scores(rfm):
    """Score each of R, F, M from 1 (worst) to 5 (best) using quintiles."""
    rfm = rfm.copy()
    # rank(method="first") breaks ties, so many customers with 1 order still split into 5 groups
    rfm["r_score"] = pd.qcut(rfm["recency_days"].rank(method="first"), 5,
                             labels=[5, 4, 3, 2, 1]).astype(int)   # fewer days = better
    rfm["f_score"] = pd.qcut(rfm["frequency"].rank(method="first"), 5,
                             labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["m_score"] = pd.qcut(rfm["monetary"].rank(method="first"), 5,
                             labels=[1, 2, 3, 4, 5]).astype(int)
    return rfm


def segment(row):
    """Name a customer group from the recency and frequency scores."""
    r, f = row["r_score"], row["f_score"]
    if r >= 4 and f >= 4:
        return "Champions"
    if r >= 3 and f >= 3:
        return "Loyal"
    if r <= 2 and f >= 3:
        return "At risk"
    if r <= 2 and f <= 2:
        return "Hibernating"
    return "New or promising"      # recent, but few orders so far


def cohort_retention(sales, drop_partial_last_month=True):
    """Share of each first-order-month cohort still buying 0, 1, 2... months later."""
    known = sales.dropna(subset=["customer_id"]).copy()

    # The last month is usually incomplete, which would look like customers vanishing
    last = known["order_date"].max()
    if drop_partial_last_month and last.day != last.days_in_month:
        known = known[known["order_date"] < last.to_period("M").start_time]

    first = known.groupby("customer_id")["order_date"].transform("min")
    known["cohort_month"] = first.dt.to_period("M")
    known["months_since"] = ((known["order_date"].dt.year - first.dt.year) * 12
                             + (known["order_date"].dt.month - first.dt.month))

    counts = (known.groupby(["cohort_month", "months_since"])["customer_id"]
              .nunique().unstack())
    return counts.div(counts[0], axis=0)
