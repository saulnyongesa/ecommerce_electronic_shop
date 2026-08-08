release: DJANGO_SETTINGS_MODULE=config.settings.prod python manage.py migrate
web: DJANGO_SETTINGS_MODULE=config.settings.prod gunicorn config.wsgi --log-file -
