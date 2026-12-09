from django.urls import path

from .views import (RecipeSearchView, SearchHistoryView, SearchHistoryDetailView,
                    FavoriteListView, FavoriteChangeView)


app_name = "recipes"

urlpatterns = [
    path("favorites/", FavoriteListView.as_view(), name="favorites"),
    path("<int:pk>/favorite/", FavoriteChangeView.as_view(), name="favorite-change"),
    path("history/", SearchHistoryView.as_view(), name="history"),
    path("history/<int:pk>/", SearchHistoryDetailView.as_view(), name="history-detail"),
    path("", RecipeSearchView.as_view(), name="search"),
]
