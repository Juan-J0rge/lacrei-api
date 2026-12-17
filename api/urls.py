from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import ConsultaViewSet, LoginView, ProfissionalViewSet

router = SimpleRouter()
router.register("profissionais", ProfissionalViewSet)
router.register("consultas", ConsultaViewSet)

urlpatterns = [path("auth/token/", LoginView.as_view(), name="token"), *router.urls]
