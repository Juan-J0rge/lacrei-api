from unittest.mock import patch

from django.test import override_settings

from .base import BaseAPITestCase


class SegurancaTests(BaseAPITestCase):
    def test_sem_autenticacao_retorna_401(self):
        self.client.credentials()
        rotas = [
            ("get", "/api/profissionais/"),
            ("post", "/api/profissionais/"),
            ("delete", f"/api/profissionais/{self.profissional.id}/"),
            ("get", f"/api/profissionais/{self.profissional.id}/consultas/"),
            ("get", "/api/consultas/"),
            ("put", f"/api/consultas/{self.consulta.id}/"),
        ]
        for metodo, rota in rotas:
            with self.subTest(metodo=metodo, rota=rota):
                self.assertEqual(getattr(self.client, metodo)(rota).status_code, 401)

    def test_token_invalido_retorna_401(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token invalido")
        self.assertEqual(self.client.get("/api/consultas/").status_code, 401)

    def test_usuario_comum_nao_exclui_403(self):
        response = self.client.delete(f"/api/consultas/{self.consulta.id}/")
        self.assertEqual(response.status_code, 403)

    def test_login(self):
        self.client.credentials()
        dados = {"username": "comum", "password": "senha-de-teste-123"}
        response = self.client.post("/api/auth/token/", dados)
        self.assertEqual(response.status_code, 200)
        self.assertIn("token", response.data)

    def test_login_com_senha_errada_e_limite_de_tentativas(self):
        self.client.credentials()
        dados = {"username": "comum", "password": "errada"}
        status = [self.client.post("/api/auth/token/", dados).status_code for _ in range(11)]
        self.assertEqual(status[0], 400)
        self.assertEqual(status[-1], 429)

    @override_settings(CORS_ALLOWED_ORIGINS=["https://app.example.com"])
    def test_cors(self):
        permitido = self.client.get("/api/consultas/", HTTP_ORIGIN="https://app.example.com")
        self.assertEqual(permitido["Access-Control-Allow-Origin"], "https://app.example.com")
        negado = self.client.get("/api/consultas/", HTTP_ORIGIN="https://outro.example.com")
        self.assertNotIn("Access-Control-Allow-Origin", negado)

    def test_log_de_acesso(self):
        with self.assertLogs("api.access", level="INFO") as logs:
            self.client.get("/api/consultas/")
        self.assertIn(f"status=200 user={self.user.id}", logs.output[0])

    def test_health(self):
        self.assertEqual(self.client.get("/health/").json(), {"status": "ok"})

    def test_health_sem_banco(self):
        with (
            patch("api.views.connection.cursor", side_effect=RuntimeError),
            self.assertLogs("api", level="ERROR"),
        ):
            self.assertEqual(self.client.get("/health/").status_code, 503)

    def test_rota_inexistente_responde_json(self):
        response = self.client.get("/nao-existe/")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response["Content-Type"], "application/json")

    def test_documentacao_e_publica(self):
        self.client.credentials()
        self.assertEqual(self.client.get("/api/schema/").status_code, 200)
        self.assertEqual(self.client.get("/api/docs/").status_code, 200)

    def test_login_no_swagger_nao_exige_token(self):
        schema = self.client.get("/api/schema/", HTTP_ACCEPT="application/json").json()
        corpo = schema["paths"]["/api/auth/token/"]["post"]["requestBody"]
        nome = corpo["content"]["application/json"]["schema"]["$ref"].split("/")[-1]
        self.assertNotIn("token", schema["components"]["schemas"][nome]["properties"])
