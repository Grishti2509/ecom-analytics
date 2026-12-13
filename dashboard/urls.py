from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("reorder/", views.reorder_list, name="reorder_list"),
]
