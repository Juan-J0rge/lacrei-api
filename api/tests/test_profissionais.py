from api.models import Profissional

from .base import PROFISSIONAL, BaseAPITestCase

URL = "/api/profissionais/"


class ProfissionalTests(BaseAPITestCase):
    def detalhe(self):
        return f"{URL}{self.profissional.id}/"

    def test_cadastrar(self):
        response = self.client.post(URL, PROFISSIONAL)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["nome_social"], "Alex Souza")
        self.assertEqual(Profissional.objects.count(), 2)

    def test_listar_e_detalhar(self):
        self.assertEqual(self.client.get(URL).data["count"], 1)
        self.assertEqual(self.client.get(self.detalhe()).data["profissao"], "Psicologia")

    def test_atualizar_completo_e_parcial(self):
        response = self.client.put(self.detalhe(), {**PROFISSIONAL, "profissao": "Psiquiatria"})
        self.assertEqual(response.data["profissao"], "Psiquiatria")
        response = self.client.patch(self.detalhe(), {"contato": "(82) 99999-0000"})
        self.assertEqual(response.status_code, 200)

    def test_equipe_exclui_profissional_sem_consultas(self):
        self.consulta.delete()
        self.autenticar(self.staff)
        self.assertEqual(self.client.delete(self.detalhe()).status_code, 204)
        self.assertFalse(Profissional.objects.exists())

    def test_nao_exclui_profissional_com_consultas(self):
        self.autenticar(self.staff)
        self.assertEqual(self.client.delete(self.detalhe()).status_code, 409)

    def test_dados_obrigatorios_ausentes(self):
        response = self.client.post(URL, {})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.data), set(PROFISSIONAL))

    def test_sanitiza_html(self):
        dados = {**PROFISSIONAL, "nome_social": "  <script>x</script>  <b>Sam</b> "}
        response = self.client.post(URL, dados)
        self.assertEqual(response.data["nome_social"], "x Sam")

    def test_recusa_texto_vazio_apos_sanitizacao(self):
        response = self.client.post(URL, {**PROFISSIONAL, "nome_social": "<b></b>"})
        self.assertEqual(response.status_code, 400)

    def test_contato_invalido(self):
        for contato in ["abc", "123", "a@", "99999-abcd"]:
            with self.subTest(contato=contato):
                response = self.client.post(URL, {**PROFISSIONAL, "contato": contato})
                self.assertEqual(response.status_code, 400)

    def test_campo_desconhecido(self):
        response = self.client.post(URL, {**PROFISSIONAL, "admin": True})
        self.assertEqual(response.status_code, 400)

    def test_json_malformado(self):
        response = self.client.post(URL, "{", content_type="application/json")
        self.assertEqual(response.status_code, 400)

    def test_texto_com_sql_e_tratado_como_dado(self):
        texto = "Robert'); DROP TABLE api_profissional;--"
        response = self.client.post(URL, {**PROFISSIONAL, "nome_social": texto})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Profissional.objects.get(pk=response.data["id"]).nome_social, texto)

    def test_inexistente(self):
        self.assertEqual(self.client.get(f"{URL}999999/").status_code, 404)
