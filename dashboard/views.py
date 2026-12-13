import csv
import uuid

import pandas as pd
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import redirect, render

from ecom.charts import pareto_chart
from ecom.cleaning import load_and_clean
from ecom.engine import build_reorder_table

from .forms import UploadForm
from functools import lru_cache

from django.contrib.auth.decorators import login_required

from .roles import analyst_required

FLAG_ORDER = {"Reorder now": 0, "At risk": 1, "OK": 2}
DEMO_PATH = settings.BASE_DIR / "data" / "demo" / "demo_orders.csv"
UPLOAD_DIR = settings.BASE_DIR / "uploads"


def _dataset(request):
    """Which file is this visitor using? Returns (path, label)."""
    name = request.session.get("dataset_file")
    if name and (UPLOAD_DIR / name).exists():
        return UPLOAD_DIR / name, request.session.get("dataset_label", "Uploaded file")
    return DEMO_PATH, "Demo dataset (synthetic)"


@lru_cache(maxsize=3)
def _analyse(path, mtime):
    """Clean the file and run the engine. Cached per (file, modified time)."""
    sales = load_and_clean(path)
    return sales, build_reorder_table(sales)


def _load_table(request):
    path, label = _dataset(request)
    sales, table = _analyse(path, path.stat().st_mtime)
    return sales, table, label


def _load_sales(request):
    sales, _, label = _load_table(request)
    return sales, label


@login_required
def home(request):
    """Overview: summary counts for the current dataset."""
    sales, table, label = _load_table(request)
    context = {
        "dataset_label": label,
        "n_rows": len(sales),
        "n_products": len(table),
        "flag_counts": table["flag"].value_counts().to_dict(),
    }
    return render(request, "dashboard/home.html", context)


@login_required
def pareto_png(request):
    """Serve the Pareto chart as a PNG image."""
    sales, _ = _load_sales(request)
    return HttpResponse(pareto_chart(sales), content_type="image/png")


def _reorder_rows(request):
    """Build the reorder rows and apply the URL filters.
    Returns (rows, flag, abc)."""
    _, table, _ = _load_table(request)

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


@login_required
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


@login_required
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


@login_required
def upload(request):
    """Upload an orders CSV, check it, and make it this visitor's dataset."""
    if request.method == "POST":
        form = UploadForm(request.POST, request.FILES)
        if form.is_valid():
            f = form.cleaned_data["file"]

            UPLOAD_DIR.mkdir(exist_ok=True)
            name = f"{uuid.uuid4().hex}.csv"
            path = UPLOAD_DIR / name
            with open(path, "wb") as out:
                for chunk in f.chunks():
                    out.write(chunk)

            try:
                _analyse(path, path.stat().st_mtime)
            except Exception:
                path.unlink()
                form.add_error("file", "The columns look right, but the data "
                                       "could not be analysed. Check the date "
                                       "and number formats.")
            else:
                request.session["dataset_file"] = name
                request.session["dataset_label"] = f"Uploaded: {f.name}"
                return redirect("home")
    else:
        form = UploadForm()
    return render(request, "dashboard/upload.html", {"form": form})


@login_required
def use_demo(request):
    """Switch back to the demo dataset."""
    request.session.pop("dataset_file", None)
    request.session.pop("dataset_label", None)
    return redirect("home")
