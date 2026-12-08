#!/bin/sh
set -e

echo "[entrypoint] Aguardando PostgreSQL em ${POSTGRES_HOST}:${POSTGRES_PORT}..."

# Aguarda o PostgreSQL ficar disponível
until python -c "
import sys, psycopg2, os, time
try:
    conn = psycopg2.connect(
        dbname=os.environ.get('POSTGRES_DB','reservas_db'),
        user=os.environ.get('POSTGRES_USER','reservas_user'),
        password=os.environ.get('POSTGRES_PASSWORD','reservas_password'),
        host=os.environ.get('POSTGRES_HOST','db'),
        port=os.environ.get('POSTGRES_PORT','5432'),
        connect_timeout=3
    )
    conn.close()
    print('[entrypoint] PostgreSQL disponível.')
except Exception as e:
    print(f'[entrypoint] PostgreSQL ainda não disponível: {e}')
    sys.exit(1)
"; do
  sleep 2
done

echo "[entrypoint] Executando migrações..."
python manage.py migrate --noinput

echo "[entrypoint] Coletando arquivos estáticos..."
python manage.py collectstatic --noinput --clear 2>/dev/null || true

echo "[entrypoint] Iniciando Gunicorn..."
exec gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 1 \
    --threads 4 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile - \
    --log-level info
