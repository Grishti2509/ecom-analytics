#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate
python manage.py create_roles
python manage.py create_demo_users
python manage.py createsuperuser --no-input || true