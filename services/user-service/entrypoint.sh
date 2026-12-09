#!/bin/sh
set -eu
python manage.py makemigrations profiles --noinput
python manage.py migrate --noinput
exec python manage.py runserver 0.0.0.0:8000
