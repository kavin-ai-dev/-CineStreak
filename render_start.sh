#!/usr/bin/env bash
set -euo pipefail
export DJANGO_SETTINGS_MODULE=config.render97
python manage.py migrate --noinput
exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-10000}" --workers 1 --worker-class gthread --threads 4 --timeout 60
