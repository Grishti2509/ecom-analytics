import pandas as pd
from django.conf import settings
from django.shortcuts import render

from ecom.cleaning import load_and_clean
from ecom.engine import build_reorder_table

FLAG_ORDER = {"Reorder now": 0, "At risk": 1, "OK": 2}


def _demo_table():
    """Load the demo dataset and run the engine. Returns (sales, table)."""
    path = settings.BASE_DIR / "data" / "demo" / "demo_orders.csv"
    sales = load_and_clean(path)
    return sales, build_reorder_table(sales)


def home(request):
    """Home page: summary counts."""
    sales, table = _demo_table()
    context = {
        "n_rows": len(sales),
        "n_products": len(table),
        "flag_counts": table["flag"].value_counts().to_dict(),
    }
    return render(request, "dashboard/home.html", context)


def reorder_list(request):
    """Table of every product with its flag, most urgent first."""
    _, table = _demo_table()

    rows = []
    for sku, row in table.iterrows():
        stockout = row["stockout_date"]
        rows.append({
            "sku": sku,
            "abc": row["abc"],
            "flag": row["flag"],
            "stock": round(row["stock"], 1),
            "on_order": round(row["on_order"], 1),
            "reorder_point": round(row["reorder_point"], 1),
            "order_qty": round(row["order_qty"], 1),
            "cover_weeks": round(row["cover_weeks"], 1),
            "stockout_date": None if pd.isna(stockout) else stockout.date(),
            "revenue": round(row["revenue"]),
        })

    # most urgent flag first, then biggest revenue first
    rows.sort(key=lambda r: (FLAG_ORDER[r["flag"]], -r["revenue"]))

    return render(request, "dashboard/reorder_list.html", {"rows": rows})
