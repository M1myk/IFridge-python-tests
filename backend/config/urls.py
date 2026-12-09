from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView


urlpatterns = [
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("swagger/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/v1/", include("config.api_urls")),
    path("accounts/", include("users.urls")),
    path("recipes/", include("recipes.urls")),
    path("", include("pantry.urls")),
    path("admin/", admin.site.urls),
]
