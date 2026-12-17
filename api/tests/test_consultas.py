from datetime import timedelta

from api.models import Consulta, Profissional

from .base import PROFISSIONAL, BaseAPITestCase, futuro

URL = "/api/consultas/"


class ConsultaTests(BaseAPITestCase):
    def detalhe(self):
        return f"{URL}{self.consulta.id}/"

    def dados(self, dias=2):
        return {"data": futuro(dias).isoformat(), "profissional": self.profissional.id}

    def test_cadastrar(self):
        self.assertEqual(self.client.post(URL, self.dados()).status_code, 201)
        self.assertEqual(Consulta.objects.count(), 2)

    def test_listar_e_detalhar(self):
        self.assertEqual(self.client.get(URL).data["count"], 1)
        response = self.client.get(self.detalhe())
        self.assertEqual(response.data["profissional"], self.profissional.id)

    def test_atualizar_completo_e_parcial(self):
        self.assertEqual(self.client.put(self.detalhe(), self.dados(5)).status_code, 200)
        response = self.client.patch(self.detalhe(), {"data": futuro(6).isoformat()})
        self.assertEqual(response.status_code, 200)

    def test_excluir(self):
        self.autenticar(self.staff)
        self.assertEqual(self.client.delete(self.detalhe()).status_code, 204)
        self.assertFalse(Consulta.objects.exists())

    def test_dados_obrigatorios_ausentes(self):
        response = self.client.post(URL, {})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.data), {"data", "profissional"})

    def test_data_no_passado(self):
        dados = {**self.dados(), "data": futuro(-1).isoformat()}
        self.assertEqual(self.client.post(URL, dados).status_code, 400)

    def test_data_e_profissional_invalidos(self):
        response = self.client.post(URL, {"data": "amanhã", "profissional": 999999})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.data), {"data", "profissional"})

    def test_horario_duplicado(self):
        dados = {
            "data": self.consulta.data.isoformat(),
            "profissional": self.profissional.id,
        }
        self.assertEqual(self.client.post(URL, dados).status_code, 400)

    def test_consulta_passada_pode_mudar_de_profissional(self):
        self.consulta.data = futuro() - timedelta(days=10)
        self.consulta.save()
        outra = Profissional.objects.create(**PROFISSIONAL)
        dados = {"data": self.consulta.data.isoformat(), "profissional": outra.id}
        self.assertEqual(self.client.put(self.detalhe(), dados).status_code, 200)

    def test_busca_por_profissional(self):
        outra = Profissional.objects.create(**PROFISSIONAL)
        Consulta.objects.create(data=futuro(3), profissional=outra)
        response = self.client.get(f"/api/profissionais/{self.profissional.id}/consultas/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([c["id"] for c in response.data["results"]], [self.consulta.id])

    def test_busca_por_profissional_inexistente_ou_invalido(self):
        for pk in ["999999", "abc", "1 OR 1=1", "9" * 30]:
            with self.subTest(pk=pk):
                response = self.client.get(f"/api/profissionais/{pk}/consultas/")
                self.assertEqual(response.status_code, 404)
