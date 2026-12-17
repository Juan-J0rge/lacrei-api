from django.db import models


class Profissional(models.Model):
    nome_social = models.CharField(max_length=150)
    profissao = models.CharField(max_length=100)
    endereco = models.CharField(max_length=255)
    contato = models.CharField(max_length=254)

    class Meta:
        ordering = ["id"]
        verbose_name_plural = "profissionais"

    def __str__(self):
        return f"{self.nome_social} ({self.profissao})"


class Consulta(models.Model):
    data = models.DateTimeField()
    # PROTECT: não é possível apagar um profissional e perder o histórico de consultas.
    profissional = models.ForeignKey(
        Profissional, on_delete=models.PROTECT, related_name="consultas"
    )

    class Meta:
        ordering = ["data", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["profissional", "data"], name="consulta_unica_por_horario"
            )
        ]

    def __str__(self):
        return f"Consulta {self.pk} em {self.data:%d/%m/%Y %H:%M}"
