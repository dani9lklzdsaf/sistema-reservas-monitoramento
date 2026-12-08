"""
Configurações para testes locais (sem PostgreSQL).
Usa SQLite em memória.
"""
from config.settings import *  # noqa: F401, F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# Desabilitar WhiteNoise storage para testes (evita collectstatic)
STATICFILES_STORAGE = "django.contrib.staticfiles.storage.StaticFilesStorage"

# Silenciar logs nos testes
LOGGING = {
    "version": 1,
    "disable_existing_loggers": True,
    "handlers": {
        "null": {"class": "logging.NullHandler"},
    },
    "root": {"handlers": ["null"], "level": "CRITICAL"},
}

# ---------------------------------------------------------------------------
# Correção de compatibilidade: Python 3.14 + Django 4.2
#
# Django 4.2 implementa Context.__copy__ chamando super().__copy__(), que
# no Python 3.14 retorna um objeto sem __dict__, causando AttributeError
# ao tentar atribuir 'dicts'. O patch abaixo restaura o comportamento
# correto de cópia rasa do Context.
# ---------------------------------------------------------------------------
try:
    from django.template.context import BaseContext

    def _patched_base_context_copy(self):
        duplicate = object.__new__(type(self))
        duplicate.__dict__.update(self.__dict__)
        return duplicate

    BaseContext.__copy__ = _patched_base_context_copy
except Exception:
    pass
