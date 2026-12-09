from django.urls import path

from .views import (
    PantryItemCreateView, PantryItemDeleteView, PantryItemUpdateView,
    PantryListView, PantryProductCreateView, ProductCreateView, ProductListView,
)


app_name = "pantry"

urlpatterns = [
    path("", ProductListView.as_view(), name="product-list"),
    path("products/add/", ProductCreateView.as_view(), name="product-add"),
    path("pantry/", PantryListView.as_view(), name="item-list"),
    path("pantry/add/", PantryItemCreateView.as_view(), name="item-add"),
    path("pantry/add/new/", PantryProductCreateView.as_view(), name="item-add-new"),
    path("pantry/<int:pk>/edit/", PantryItemUpdateView.as_view(), name="item-edit"),
    path("pantry/<int:pk>/delete/", PantryItemDeleteView.as_view(), name="item-delete"),
]
