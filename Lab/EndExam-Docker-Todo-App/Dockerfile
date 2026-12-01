# Official Python image, slim variant (Debian based, no compilers or docs).
# Django 6.1 needs Python 3.12 or newer.
FROM python:3.13-slim

# Do not write .pyc files, and send print/log output straight to `docker logs`.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Every following command runs inside /app.
WORKDIR /app

# Copy only the dependency list first, so this layer is cached
# and pip does not run again when only the source code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application source code (.dockerignore keeps out docker-data, venvs, caches).
COPY . .

# Collect CSS, JS and images into /app/staticfiles; WhiteNoise serves them from there.
RUN python manage.py collectstatic --noinput

# Run as an ordinary user instead of root. /app/data is where the database lives
# and where docker-data/ from the host gets mounted.
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appuser /app
USER appuser

# Application settings: port, database folder and production mode.
ENV PORT=8000 \
    DATA_DIR=/app/data \
    DJANGO_DEBUG=0

# The port the application listens on inside the container.
EXPOSE 8000

# Create or update the tables in /app/data/db.sqlite3, then start Gunicorn.
# 0.0.0.0 makes it reachable through the published port, not only from inside the container.
CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn todo_project.wsgi:application --bind 0.0.0.0:${PORT} --workers 2 --access-logfile -"]
