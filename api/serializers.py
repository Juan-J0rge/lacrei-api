import re

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.utils import timezone
from rest_framework import serializers

from .models import Consulta, Profissional
from .sanitizers import sanitize_text

TELEFONE_REGEX = re.compile(r"^\+?[\d\s().-]+$")


class StrictModelSerializer(serializers.ModelSerializer):
    """Recusa campos desconhecidos em vez de ignorá-los em silêncio."""

    def to_internal_value(self, data):
        if isinstance(data, dict):
            writable = {name for name, field in self.fields.items() if not field.read_only}
            unknown = set(data) - writable
            if unknown:
                raise serializers.ValidationError(
                    {name: ["Campo não permitido."] for name in sorted(unknown)}
                )
        return super().to_internal_value(data)


class SanitizedCharField(serializers.CharField):
    """Sanitiza antes de checar obrigatoriedade e tamanho (ex.: "<b></b>" vira vazio)."""

    def run_validation(self, data=serializers.empty):
        if isinstance(data, str):
            data = sanitize_text(data)
        return super().run_validation(data)


class ProfissionalSerializer(StrictModelSerializer):
    nome_social = SanitizedCharField(min_length=2, max_length=150)
    profissao = SanitizedCharField(min_length=2, max_length=100)
    endereco = SanitizedCharField(min_length=5, max_length=255)
    contato = SanitizedCharField(max_length=254, help_text="E-mail ou telefone com DDD.")

    class Meta:
        model = Profissional
        fields = ["id", "nome_social", "profissao", "endereco", "contato"]

    def validate_contato(self, value):
        if "@" in value:
            try:
                validate_email(value)
            except DjangoValidationError as exc:
                raise serializers.ValidationError("Informe um e-mail válido.") from exc
            return value
        digits = re.sub(r"\D", "", value)
        if not TELEFONE_REGEX.match(value) or not 10 <= len(digits) <= 13:
            raise serializers.ValidationError("Informe um e-mail ou um telefone com DDD.")
        return value


class ConsultaSerializer(StrictModelSerializer):
    class Meta:
        model = Consulta
        fields = ["id", "data", "profissional"]

    def validate_data(self, value):
        # Permite editar uma consulta antiga desde que a data dela não mude.
        unchanged = self.instance is not None and self.instance.data == value
        if not unchanged and value <= timezone.now():
            raise serializers.ValidationError("A data da consulta deve ser futura.")
        return value
