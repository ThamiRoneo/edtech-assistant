FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Demo deployment runs the Celery worker in the same container as the web
# service to avoid a second always-on Render service. Local Compose overrides
# this command and keeps its dedicated celery_worker container.
CMD sh -c "if [ \"${EMBED_CELERY_WORKER:-true}\" != \"false\" ]; then celery -A app.tasks worker --loglevel=info --concurrency=1 & fi; exec gunicorn app.main:app -k uvicorn.workers.UvicornWorker -w ${WEB_CONCURRENCY:-1} -b 0.0.0.0:${PORT:-8000} --timeout 60 --graceful-timeout 30"
