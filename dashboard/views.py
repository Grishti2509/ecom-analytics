import pandas as pd
from django.conf import settings
from django.shortcuts import render
from ecom.cleaning import load_and_clean
from ecom.engine import build_reorder_table
from django.http import HttpResponse
from ecom.charts import pareto_chart
from .forms import UploadForm
import csv

FLAG_ORDER = {"Reorder now": 0, "At risk": 1, "OK": 2}


def _demo_sales():
    """Load and clean the demo dataset."""
    path = settings.BASE_DIR / "data" / "demo" / "demo_orders.csv"
    return load_and_clean(path)


def _demo_table():
    """Run the engine on the demo dataset. Returns (sales, table)."""
    sales = _demo_sales()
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


def _reorder_rows(request):
    """Build the reorder rows, apply the filters from the URL.
    Returns (rows, flag, abc)."""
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

    rows.sort(key=lambda r: (FLAG_ORDER[r["flag"]], -r["revenue"]))

    flag = request.GET.get("flag", "")
    abc = request.GET.get("abc", "")
    if flag:
        rows = [r for r in rows if r["flag"] == flag]
    if abc:
        rows = [r for r in rows if r["abc"] == abc]
    return rows, flag, abc


def reorder_list(request):
    """Table of products with filters, most urgent first."""
    rows, flag, abc = _reorder_rows(request)
    context = {
        "rows": rows,
        "flag": flag,
        "abc": abc,
        "flag_choices": list(FLAG_ORDER),
        "abc_choices": ["A", "B", "C"],
    }
    return render(request, "dashboard/reorder_list.html", context)


def reorder_csv(request):
    """Download the (filtered) reorder list as a CSV file."""
    rows, _, _ = _reorder_rows(request)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="reorder_list.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "sku", "class", "flag", "stock", "on_order", "reorder_point",
        "order_qty", "cover_weeks", "projected_stockout", "revenue",
    ])
    for r in rows:
        writer.writerow([
            r["sku"], r["abc"], r["flag"], r["stock"], r["on_order"],
            r["reorder_point"], r["order_qty"], r["cover_weeks"],
            r["stockout_date"] or "", r["revenue"],
        ])
    return response


def pareto_png(request):
    """Serve the Pareto chart as a PNG image."""
    sales = _demo_sales()
    return HttpResponse(pareto_chart(sales), content_type="image/png")


def upload(request):
    """Upload page: validate an orders CSV (analysis comes later)."""
    n_rows = None
    if request.method == "POST":
        form = UploadForm(request.POST, request.FILES)
        if form.is_valid():
            f = form.cleaned_data["file"]
            n_rows = len(pd.read_csv(
                f, encoding="ISO-8859-1", usecols=["InvoiceNo"]))
    else:
        form = UploadForm()
    return render(request, "dashboard/upload.html", {"form": form, "n_rows": n_rows})
