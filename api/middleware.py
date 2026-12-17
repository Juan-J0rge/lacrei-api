import logging
import time

logger = logging.getLogger("api.access")


class AccessLogMiddleware:
    """Registra cada requisição. Não grava corpo, query string nem token (LGPD)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.perf_counter()
        response = self.get_response(request)
        user = getattr(response, "api_user_id", None)
        level = logging.INFO
        if response.status_code >= 500:
            level = logging.ERROR
        elif response.status_code >= 400:
            level = logging.WARNING
        logger.log(
            level,
            "method=%s path=%s status=%s user=%s duration_ms=%.1f",
            request.method,
            request.path,
            response.status_code,
            user or "anon",
            (time.perf_counter() - start) * 1000,
        )
        return response
