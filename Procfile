web: gunicorn soulseer.wsgi:application --bind 0.0.0.0:$PORT --workers 3
worker: celery -A soulseer worker --loglevel=info
