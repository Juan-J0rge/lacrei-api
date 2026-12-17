"""Limpeza dos textos recebidos antes da validação e gravação."""

import re
import unicodedata

from django.utils.html import strip_tags


def sanitize_text(value):
    """Remove HTML e caracteres de controle e normaliza os espaços."""
    value = strip_tags(value)
    value = "".join(c for c in value if c.isspace() or unicodedata.category(c) != "Cc")
    return re.sub(r"\s+", " ", value).strip()
