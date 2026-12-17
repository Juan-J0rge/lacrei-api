from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from api.views import health

urlpatterns = [
    path("health/", health, name="health"),
    path("api/", include("api.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
]

# Erros fora das views do DRF também respondem em JSON.
handler400 = "rest_framework.exceptions.bad_request"
handler404 = "api.views.not_found"
handler500 = "rest_framework.exceptions.server_error"
