import csv
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render

from ecom.backtest import backtest_summary
from ecom.charts import backtest_chart, cohort_heatmap, demand_chart, pareto_chart
from ecom.cleaning import load_and_clean
from ecom.customers import add_scores, cohort_retention, rfm_table, segment
from ecom.engine import build_reorder_table
from ecom.inventory import weekly_demand_table

from .forms import UploadForm
from .models import Dataset
from .roles import analyst_required

FLAG_ORDER = {"Reorder now": 0, "At risk": 1, "OK": 2}
DEMO_PATH = settings.BASE_DIR / "data" / "demo" / "demo_orders.csv"


def _dataset(request):
    """The active dataset shared by everyone. Returns (path, label)."""
    ds = Dataset.objects.filter(is_active=True).first()
    if ds and Path(ds.file.path).exists():
        return Path(ds.file.path), f"Uploaded: {ds.name}"
    return DEMO_PATH, "Demo dataset (synthetic)"


@lru_cache(maxsize=3)
def _analyse(path, mtime):
    """Clean the file and run the engine. Cached per (file, modified time)."""
    sales = load_and_clean(path)
    return sales, build_reorder_table(sales)


@lru_cache(maxsize=3)
def _weekly(path, mtime):
    """Weekly demand table (one column per product). Cached like _analyse."""
    sales, _ = _analyse(path, mtime)
    return weekly_demand_table(sales)


@lru_cache(maxsize=3)
def _backtest(path, mtime):
    """Backtest summary table. Cached like _analyse (this one is slow)."""
    sales, _ = _analyse(path, mtime)
    return backtest_summary(sales)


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


def _row(sku, row):
    """One product's numbers, rounded for display."""
    stockout = row["stockout_date"]
    return {
        "sku": sku,
        "abc": row["abc"],
        "flag": row["flag"],
        "stock": round(row["stock"], 1),
        "on_order": round(row["on_order"], 1),
        "forecast_week": round(row["forecast_week"], 1),
        "reorder_point": round(row["reorder_point"], 1),
        "order_qty": round(row["order_qty"], 1),
        "cover_weeks": round(row["cover_weeks"], 1),
        "stockout_date": None if pd.isna(stockout) else stockout.date(),
        "revenue": round(row["revenue"]),
    }


def _reorder_rows(request):
    """Build the reorder rows and apply the URL filters.
    Returns (rows, flag, abc)."""
    _, table, _ = _load_table(request)

    rows = [_row(sku, row) for sku, row in table.iterrows()]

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


@analyst_required
def upload(request):
    """Upload an orders CSV and make it the active dataset for everyone."""
    if request.method == "POST":
        form = UploadForm(request.POST, request.FILES)
        if form.is_valid():
            f = form.cleaned_data["file"]
            ds = Dataset(name=f.name, file=f, uploaded_by=request.user)
            ds.save()  # this also writes the file to uploads/datasets/
            path = Path(ds.file.path)

            try:
                _analyse(path, path.stat().st_mtime)
            except Exception:
                ds.file.delete(save=False)
                ds.delete()
                form.add_error("file", "The columns look right, but the data "
                                       "could not be analysed. Check the date "
                                       "and number formats.")
            else:
                Dataset.objects.exclude(pk=ds.pk).update(is_active=False)
                ds.is_active = True
                ds.save()
                return redirect("home")
    else:
        form = UploadForm()
    return render(request, "dashboard/upload.html", {"form": form})


@analyst_required
def use_demo(request):
    """Switch everyone back to the demo dataset."""
    Dataset.objects.update(is_active=False)
    return redirect("home")


@login_required
def customers(request):
    """Customer segments (RFM) and cohort retention."""
    sales, label = _load_sales(request)

    rfm = add_scores(rfm_table(sales))
    rfm["segment"] = rfm.apply(segment, axis=1)
    summary = (
        rfm.groupby("segment")
        .agg(customers=("monetary", "size"), revenue=("monetary", "sum"))
        .sort_values("revenue", ascending=False)
    )
    total_customers = summary["customers"].sum()
    total_revenue = summary["revenue"].sum()

    segments = [
        {
            "name": name,
            "customers": int(r["customers"]),
            "customer_share": round(100 * r["customers"] / total_customers, 1),
            "revenue_share": round(100 * r["revenue"] / total_revenue, 1),
        }
        for name, r in summary.iterrows()
    ]
    context = {"dataset_label": label, "segments": segments}
    return render(request, "dashboard/customers.html", context)


@login_required
def cohort_png(request):
    """Serve the cohort retention heatmap as a PNG image."""
    sales, _ = _load_sales(request)
    png = cohort_heatmap(cohort_retention(sales))
    return HttpResponse(png, content_type="image/png")


@login_required
def product_detail(request, sku):
    """One product: its numbers and its demand chart."""
    _, table, label = _load_table(request)
    if sku not in table.index:
        raise Http404("No such product in this dataset.")
    context = {"dataset_label": label, "p": _row(sku, table.loc[sku])}
    return render(request, "dashboard/product.html", context)


@login_required
def demand_png(request, sku):
    """Serve one product's weekly demand chart as a PNG image."""
    path, _ = _dataset(request)
    weekly = _weekly(path, path.stat().st_mtime)
    if sku not in weekly.columns:
        raise Http404("No such product in this dataset.")
    return HttpResponse(demand_chart(weekly[sku], sku), content_type="image/png")


@login_required
def backtest(request):
    """Backtest: dynamic policy vs fixed-buffer rules."""
    path, label = _dataset(request)
    summary = _backtest(path, path.stat().st_mtime)

    dyn = summary[summary["kind"] == "dynamic"].iloc[0]
    static = summary[summary["kind"] == "static"]

    # Fill rate a fixed rule gets at the dynamic policy's cost (only if tested
    # fixed rules reach that cost; otherwise we'd be guessing).
    same_cost_fill = None
    if dyn["holding_cost"] <= static["holding_cost"].max():
        same_cost_fill = round(100 * float(np.interp(
            dyn["holding_cost"], static["holding_cost"], static["fill_rate"])), 1)

    context = {
        "dataset_label": label,
        "dyn_fill": round(100 * dyn["fill_rate"], 1),
        "dyn_cost": round(dyn["holding_cost"]),
        "same_cost_fill": same_cost_fill,
        "rows": [
            {"policy": r["policy"], "cost": round(r["holding_cost"]),
             "fill": round(100 * r["fill_rate"], 1)}
            for _, r in summary.iterrows()
        ],
    }
    return render(request, "dashboard/backtest.html", context)


@login_required
def backtest_png(request):
    """Serve the backtest chart as a PNG image."""
    path, _ = _dataset(request)
    summary = _backtest(path, path.stat().st_mtime)
    return HttpResponse(backtest_chart(summary), content_type="image/png")
