FROM node:20-alpine AS frontend-builder

WORKDIR /frontend

COPY app/frontend/package.json app/frontend/package-lock.json ./
RUN npm ci

COPY app/frontend/ ./
ENV VITE_API_BASE_URL=/api/v1
RUN npm run build


FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    SERVE_FRONTEND=true \
    DATABASE_URL=sqlite:///./tourneyhub.db \
    AUTO_SEED_DEMO_DATA=true \
    PORT=8000

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY alembic.ini ./
COPY migrations/ ./migrations/
COPY app/ ./app/
COPY scripts/ ./scripts/
COPY --from=frontend-builder /frontend/dist ./app/frontend/dist

EXPOSE 8000

CMD ["sh", "-c", "python scripts/wait_for_db.py && alembic upgrade head && ([ \"$AUTO_SEED_DEMO_DATA\" != \"true\" ] || python scripts/seed_demo_data.py) && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
