#!/usr/bin/env bash
set -euo pipefail
python -m pip install -r requirements.txt
python -m pip check
python manage.py check --settings=config.render97
python manage.py collectstatic --noinput --settings=config.render97
