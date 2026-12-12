"""Generate a realistic fake order log in the same raw format as the Kaggle file."""
import numpy as np
import pandas as pd

START = pd.Timestamp("2010-12-01")
END = pd.Timestamp("2011-12-09")


def _open_days():
    """Days the fake shop trades: no Saturdays, closed over Christmas."""
    days = pd.date_range(START, END, freq="D")
    is_saturday = days.day_of_week == 5
    is_christmas = ((days.month == 12) & (days.day >= 24)) | (
        (days.month == 1) & (days.day <= 3))
    return days[~is_saturday & ~is_christmas]


def _season_weights(days):
    """Busier from September to November, like the real shop."""
    t = (days - START).days.to_numpy()
    return 1 + 1.2 * np.clip((t - 270) / 60, 0, 1)


def _timestamp(day, rng):
    return day + pd.Timedelta(hours=int(rng.integers(8, 18)), minutes=int(rng.integers(0, 60)))


def _format_date(ts):
    return f"{ts.month}/{ts.day}/{ts.year} {ts.hour}:{ts.minute:02d}"


def make_demo_orders(seed=42, n_customers=700, n_skus=150, n_guest_orders=1500):
    """Return a DataFrame shaped exactly like the raw Online Retail CSV."""
    rng = np.random.default_rng(seed)

    # ---- products: a few popular, many rare ----
    codes = [f"{20000 + i}" for i in range(n_skus)]
    popularity = 1 / np.arange(1, n_skus + 1) ** 0.9
    popularity = popularity / popularity.sum()
    prices = np.clip(rng.lognormal(1.0, 0.7, n_skus), 0.29, 40).round(2)

    # ---- trading days and how busy each one is ----
    days = _open_days()
    day_weights = _season_weights(days)

    # ---- customers ----
    kinds = rng.choice(["wholesale", "regular", "occasional"],
                       size=n_customers, p=[0.12, 0.38, 0.50])
    per_year = {"wholesale": 28, "regular": 8, "occasional": 2}
    lines_mean = {"wholesale": 8, "regular": 4, "occasional": 2.5}
    qty_scale = {"wholesale": 14, "regular": 3, "occasional": 1.5}
    join_day = rng.integers(0, 330, n_customers)
    country = rng.choice(["United Kingdom", "Germany", "France", "EIRE"], size=n_customers,
                         p=[0.90, 0.04, 0.04, 0.02])

    orders = []     # each: (timestamp, customer_id or None, country, kind)
    for i in range(n_customers):
        kind = kinds[i]
        active_days = days[(days - START).days.to_numpy() >= join_day[i]]
        weights = day_weights[(days - START).days.to_numpy() >= join_day[i]]
        expected = per_year[kind] * len(active_days) / 300
        n_orders = max(1, rng.poisson(expected))
        chosen = rng.choice(len(active_days), size=n_orders,
                            p=weights / weights.sum())
        for k in chosen:
            orders.append(
                (_timestamp(active_days[k], rng), 12000 + i, country[i], kind))

    for k in rng.choice(len(days), size=n_guest_orders, p=day_weights / day_weights.sum()):
        orders.append((_timestamp(days[k], rng),
                      None, "United Kingdom", "guest"))
    lines_mean["guest"], qty_scale["guest"] = 3, 1.5

    orders.sort(key=lambda o: o[0])

    # ---- turn orders into invoice lines ----
    rows = []
    invoice_no = 536000
    cancel_no = 560000
    for ts, customer, ctry, kind in orders:
        invoice_no += 1
        n_lines = int(np.clip(1 + rng.poisson(lines_mean[kind]), 1, 25))
        picks = rng.choice(n_skus, size=min(n_lines, n_skus),
                           replace=False, p=popularity)
        bulk = 10 if rng.random() < 0.03 else 1              # occasional huge order
        lines = []
        for p in picks:
            qty = max(1, int(rng.lognormal(
                np.log(qty_scale[kind]), 0.8))) * bulk
            lines.append(
                (codes[p], f"DEMO PRODUCT {codes[p]}", qty, ts, prices[p]))
        if rng.random() < 0.08:
            lines.append(("POST", "POSTAGE", 1, ts, 18.0))
        if rng.random() < 0.01:
            lines.append(("M", "Manual", 1, ts, 5.0))
        for code, desc, qty, when, price in lines:
            rows.append((str(invoice_no), code, desc,
                        qty, when, price, customer, ctry))

        # about 2% of known-customer orders are cancelled in full shortly after
        if customer is not None and rng.random() < 0.02:
            cancel_no += 1
            when = ts + pd.Timedelta(minutes=int(rng.integers(5, 40)))
            for code, desc, qty, _, price in lines:
                rows.append((f"C{cancel_no}", code, desc, -
                            qty, when, price, customer, ctry))

    df = pd.DataFrame(rows, columns=["InvoiceNo", "StockCode", "Description", "Quantity",
                                     "InvoiceDate", "UnitPrice", "CustomerID", "Country"])

    # ---- a few stock adjustments: no customer, no price ----
    adj = df.sample(30, random_state=seed).copy()
    adj["InvoiceNo"] = [str(570000 + i) for i in range(len(adj))]
    adj["Quantity"] = -rng.integers(1, 30, len(adj))
    adj["UnitPrice"] = 0.0
    adj["CustomerID"] = np.nan
    adj["Description"] = np.nan
    df = pd.concat([df, adj], ignore_index=True)

    # ---- make it messy on purpose ----
    # a few sloppy product codes
    messy = rng.random(len(df)) < 0.02
    df.loc[messy, "StockCode"] = " " + \
        df.loc[messy, "StockCode"].str.lower() + " "
    df = pd.concat([df, df.sample(frac=0.005, random_state=seed)],
                   ignore_index=True)   # duplicates

    df["InvoiceDate"] = df["InvoiceDate"].map(_format_date)
    df["CustomerID"] = df["CustomerID"].astype(float)
    return df.sample(frac=1, random_state=seed).reset_index(drop=True)
