from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import (
    PantryItemViewSet, ProductViewSet, RecipeIngredientViewSet, RecipeViewSet,
    SummaryAPIView, TagViewSet,
)


router = DefaultRouter()
router.register("products", ProductViewSet, basename="product")
router.register("tags", TagViewSet, basename="tag")
router.register("recipes", RecipeViewSet, basename="recipe")
router.register("ingredients", RecipeIngredientViewSet, basename="ingredient")
router.register("pantry", PantryItemViewSet, basename="pantry-item")

urlpatterns = [
    path("summary/", SummaryAPIView.as_view(), name="api-summary"),
    path("", include(router.urls)),
]
