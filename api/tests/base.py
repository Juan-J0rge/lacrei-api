from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from api.models import Consulta, Profissional

PROFISSIONAL = {
    "nome_social": "Alex Souza",
    "profissao": "Psicologia",
    "endereco": "Rua das Flores, 100 - Maceió/AL",
    "contato": "alex@example.com",
}


def futuro(dias=1):
    return (timezone.now() + timedelta(days=dias)).replace(microsecond=0)


class BaseAPITestCase(APITestCase):
    def setUp(self):
        cache.clear()  # zera o contador do limite de tentativas de login
        self.user = User.objects.create_user("comum", password="senha-de-teste-123")
        self.staff = User.objects.create_user(
            "equipe", password="senha-de-teste-123", is_staff=True
        )
        self.profissional = Profissional.objects.create(**PROFISSIONAL)
        self.consulta = Consulta.objects.create(data=futuro(), profissional=self.profissional)
        self.autenticar(self.user)

    def autenticar(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
