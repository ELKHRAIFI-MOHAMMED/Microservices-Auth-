#!/bin/sh
set -eu

python ensure_key.py
python manage.py makemigrations accounts --noinput
python manage.py migrate --noinput
exec python manage.py runserver 0.0.0.0:8000
