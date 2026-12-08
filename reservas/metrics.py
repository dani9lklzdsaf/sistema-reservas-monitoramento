"""
Métricas Prometheus para o Sistema de Reservas.

Utiliza o singleton do prometheus_client para evitar registro duplicado
quando o Django recarrega módulos no modo DEBUG ou em múltiplos workers.
"""

import logging
from prometheus_client import Counter, Histogram, Gauge, REGISTRY

logger = logging.getLogger("reservas.metrics")


def _get_or_create_counter(name, documentation, labelnames=None):
    """Retorna métrica existente ou cria nova, evitando erro de registro duplicado."""
    labelnames = labelnames or []
    try:
        return Counter(name, documentation, labelnames)
    except ValueError:
        return REGISTRY._names_to_collectors.get(name) or \
               REGISTRY._names_to_collectors.get(name + "_total")


def _get_or_create_histogram(name, documentation, labelnames=None, buckets=None):
    labelnames = labelnames or []
    kwargs = {}
    if buckets:
        kwargs["buckets"] = buckets
    try:
        return Histogram(name, documentation, labelnames, **kwargs)
    except ValueError:
        return REGISTRY._names_to_collectors.get(name)


# ---------------------------------------------------------------------------
# Métricas de negócio
# ---------------------------------------------------------------------------
try:
    RESERVAS_CRIADAS = Counter(
        "reservas_criadas_total",
        "Total de reservas criadas com sucesso",
    )
except ValueError:
    RESERVAS_CRIADAS = REGISTRY._names_to_collectors.get("reservas_criadas_total")

try:
    RESERVAS_CANCELADAS = Counter(
        "reservas_canceladas_total",
        "Total de reservas canceladas",
    )
except ValueError:
    RESERVAS_CANCELADAS = REGISTRY._names_to_collectors.get("reservas_canceladas_total")

try:
    RESERVAS_CONFLITANTES = Counter(
        "reservas_conflitantes_total",
        "Total de tentativas de reservas conflitantes rejeitadas",
    )
except ValueError:
    RESERVAS_CONFLITANTES = REGISTRY._names_to_collectors.get("reservas_conflitantes_total")

try:
    RESERVAS_CONCLUIDAS = Counter(
        "reservas_concluidas_total",
        "Total de reservas finalizadas/concluídas",
    )
except ValueError:
    RESERVAS_CONCLUIDAS = REGISTRY._names_to_collectors.get("reservas_concluidas_total")

# ---------------------------------------------------------------------------
# Métricas técnicas
# ---------------------------------------------------------------------------
try:
    HTTP_REQUESTS_TOTAL = Counter(
        "http_requests_total",
        "Total de requisições HTTP recebidas",
        ["method", "endpoint", "status_code"],
    )
except ValueError:
    HTTP_REQUESTS_TOTAL = REGISTRY._names_to_collectors.get("http_requests_total")

try:
    HTTP_REQUEST_DURATION = Histogram(
        "http_request_duration_seconds",
        "Duração das requisições HTTP em segundos",
        ["method", "endpoint"],
        buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
    )
except ValueError:
    HTTP_REQUEST_DURATION = REGISTRY._names_to_collectors.get("http_request_duration_seconds")

try:
    APPLICATION_ERRORS = Counter(
        "application_errors_total",
        "Total de erros da aplicação (HTTP 5xx)",
    )
except ValueError:
    APPLICATION_ERRORS = REGISTRY._names_to_collectors.get("application_errors_total")
