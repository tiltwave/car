from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from core.views import api_root, health, readiness

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz/", health, name="health"),
    path("readyz/", readiness, name="readiness"),
    path("api/v1/", api_root, name="api-root"),
    path("api/v1/accounts/", include("accounts.urls")),
    path("api/v1/vehicles/", include("vehicles.urls")),
    path("api/v1/reservations/", include("reservations.urls")),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/v1/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
