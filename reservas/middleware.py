"""
Middleware de métricas HTTP para o Sistema de Reservas.

Registra automaticamente contagem e duração de cada requisição.
Registra erros 5xx na métrica application_errors_total.
"""

import time
import logging

logger = logging.getLogger("reservas.middleware")

# Endpoints que não devem ser instrumentados individualmente para evitar
# cardinalidade excessiva (ex.: URLs dinâmicas com IDs).
_SKIP_PATHS = {"/metrics", "/health/", "/favicon.ico"}


def _normalize_path(path: str) -> str:
    """Normaliza caminhos com IDs numéricos para evitar explosão de labels."""
    import re
    # Substitui segmentos numéricos por {id}
    normalized = re.sub(r"/\d+/", "/{id}/", path)
    normalized = re.sub(r"/\d+$", "/{id}", normalized)
    return normalized


class MetricsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        # Importação tardia para garantir que o Django já inicializou
        from reservas.metrics import HTTP_REQUESTS_TOTAL, HTTP_REQUEST_DURATION, APPLICATION_ERRORS
        self.requests_counter = HTTP_REQUESTS_TOTAL
        self.duration_histogram = HTTP_REQUEST_DURATION
        self.errors_counter = APPLICATION_ERRORS

    def __call__(self, request):
        start = time.time()
        response = self.get_response(request)
        duration = time.time() - start

        path = request.path
        if path not in _SKIP_PATHS:
            endpoint = _normalize_path(path)
            method = request.method
            status = str(response.status_code)

            self.requests_counter.labels(
                method=method,
                endpoint=endpoint,
                status_code=status,
            ).inc()

            self.duration_histogram.labels(
                method=method,
                endpoint=endpoint,
            ).observe(duration)

            if response.status_code >= 500:
                self.errors_counter.inc()
                logger.error(
                    "Erro HTTP %s em %s %s — duração: %.3fs",
                    response.status_code,
                    method,
                    path,
                    duration,
                )

        return response
