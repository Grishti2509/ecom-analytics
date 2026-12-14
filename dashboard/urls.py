from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("reorder/", views.reorder_list, name="reorder_list"),
    path("charts/pareto.png", views.pareto_png, name="pareto_png"),
    path("reorder/export.csv", views.reorder_csv, name="reorder_csv"),
    path("upload/", views.upload, name="upload"),
    path("use-demo/", views.use_demo, name="use_demo"),
    path("customers/", views.customers, name="customers"),
    path("charts/cohort.png", views.cohort_png, name="cohort_png"),
    path("product/<str:sku>/", views.product_detail, name="product"),
    path("charts/demand/<str:sku>.png", views.demand_png, name="demand_png"),
    path("backtest/", views.backtest, name="backtest"),
    path("charts/backtest.png", views.backtest_png, name="backtest_png"),
]
