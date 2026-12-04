# Multi-stage production Dockerfile for FixConnect Platform
FROM python:3.11-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Final non-root runtime image
FROM python:3.11-slim AS runner

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    default-mysql-client \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system fixconnect \
    && useradd --system --gid fixconnect --create-home fixconnect

COPY --from=builder /install /usr/local

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    FLASK_ENV=production \
    PORT=5000

COPY --chown=fixconnect:fixconnect . /app

RUN mkdir -p /app/instance/uploads /app/database/audit_logs \
    && chown -R fixconnect:fixconnect /app/instance /app/database

USER fixconnect

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD curl -fsS http://localhost:5000/api/health/ready || exit 1

ENTRYPOINT ["gunicorn"]
CMD ["--config", "gunicorn.conf.py", "backend.app:create_app('production')"]
