FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    FLASK_APP=backend.python_service.app:app

WORKDIR /app

RUN groupadd --system appuser && useradd --system --gid appuser --home /app appuser

COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY api ./api
COPY backend ./backend
COPY database/migrations ./database/migrations
COPY frontend ./frontend

RUN mkdir -p /app/database && chown -R appuser:appuser /app

USER appuser

EXPOSE 5000

CMD ["sh", "-c", "flask db upgrade --directory database/migrations && gunicorn --bind 0.0.0.0:${PORT:-5000} --workers 2 backend.python_service.app:app"]
