import pandas as pd
from ecom.cleaning import load_and_clean

sales = load_and_clean("data/raw/data.csv")
known = sales.dropna(subset=["customer_id"]).copy()

# Each customer's first order date, copied onto all of their rows
first = known.groupby("customer_id")["order_date"].transform("min")

# Cohort = the month of the customer's first order
known["cohort_month"] = first.dt.to_period("M")

# How many months after that first month is this order?
known["months_since"] = ((known["order_date"].dt.year - first.dt.year) * 12
                         + (known["order_date"].dt.month - first.dt.month))

# Unique customers active per (cohort, months since first order)
counts = known.groupby(["cohort_month", "months_since"])[
    "customer_id"].nunique().unstack()

cohort_size = counts[0]            # month 0 = everyone in the cohort
retention = counts.div(cohort_size, axis=0)

pd.set_option("display.width", 200)
print("--- cohort sizes ---")
print(cohort_size)
print("\n--- retention, first 7 months (1.00 = 100%) ---")
print(retention.round(2).iloc[:, :7])
