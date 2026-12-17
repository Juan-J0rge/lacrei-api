import logging

from django.db import connection
from django.db.models import ProtectedError
from django.http import JsonResponse
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from .models import Consulta, Profissional
from .serializers import ConsultaSerializer, ProfissionalSerializer

logger = logging.getLogger("api")


class UserIdLogMixin:
    """Entrega ao log de acesso o id de quem foi autenticado pelo DRF."""

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response.api_user_id = getattr(getattr(request, "user", None), "pk", None)
        return response


class ProfissionalViewSet(UserIdLogMixin, viewsets.ModelViewSet):
    queryset = Profissional.objects.all()
    serializer_class = ProfissionalSerializer
    lookup_value_regex = r"\d{1,18}"

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "Profissional possui consultas e não pode ser excluído."},
                status=status.HTTP_409_CONFLICT,
            )

    @extend_schema(responses=ConsultaSerializer(many=True))
    @action(detail=True, methods=["get"])
    def consultas(self, request, pk=None):
        """Lista as consultas de um profissional. Responde 404 se ele não existir."""
        page = self.paginate_queryset(self.get_object().consultas.all())
        return self.get_paginated_response(ConsultaSerializer(page, many=True).data)


class ConsultaViewSet(UserIdLogMixin, viewsets.ModelViewSet):
    queryset = Consulta.objects.all()
    serializer_class = ConsultaSerializer
    lookup_value_regex = r"\d{1,18}"


class LoginView(UserIdLogMixin, ObtainAuthToken):
    """Troca usuário e senha por um token. Limitado para dificultar força bruta."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"


def health(request):
    """Usado pelo Docker e pelo pipeline para saber se a aplicação e o banco estão de pé."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        logger.exception("Falha no health check")
        return JsonResponse({"status": "indisponivel"}, status=503)
    return JsonResponse({"status": "ok"})


def not_found(request, exception):
    return JsonResponse({"detail": "Não encontrado."}, status=404)
