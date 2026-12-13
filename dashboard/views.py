from django.conf import settings
from django.shortcuts import render

from ecom.cleaning import load_and_clean
from ecom.engine import build_reorder_table


def home(request):
    """Home page: run the engine on the demo dataset and show a summary."""
    path = settings.BASE_DIR / "data" / "demo" / "demo_orders.csv"
    sales = load_and_clean(path)
    table = build_reorder_table(sales)

    context = {
        "n_rows": len(sales),
        "n_products": len(table),
        "flag_counts": table["flag"].value_counts().to_dict(),
    }
    return render(request, "dashboard/home.html", context)
