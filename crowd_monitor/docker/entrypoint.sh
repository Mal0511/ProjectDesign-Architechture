#!/bin/bash
set -e

echo "==> Waiting for MySQL to be ready..."
until python -c "
import MySQLdb
try:
    MySQLdb.connect(
        host='${DB_HOST:-db}',
        port=int('${DB_PORT:-3306}'),
        user='${DB_USER:-root}',
        passwd='${DB_PASSWORD:-}',
        db='${DB_NAME:-crowd_monitor}',
    )
    print('MySQL is ready!')
except Exception as e:
    print(f'MySQL not ready: {e}')
    exit(1)
" 2>/dev/null; do
    echo "   MySQL is unavailable - sleeping 3s..."
    sleep 3
done

echo "==> Running database migrations..."
python manage.py migrate --noinput

echo "==> Collecting static files..."
python manage.py collectstatic --noinput

echo "==> Seeding initial data..."
python manage.py seed_data

echo "==> Starting Gunicorn server..."
exec gunicorn crowd_monitor.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 1 \
    --threads 5 \
    --timeout "${GUNICORN_TIMEOUT:-300}" \
    --access-logfile - \
    --error-logfile -
