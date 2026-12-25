FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system tv \
    && useradd --system --gid tv --home-dir /app tv

COPY --chown=tv:tv app ./app
COPY --chown=tv:tv alembic ./alembic
COPY --chown=tv:tv alembic.ini .
COPY --chown=tv:tv certs ./certs
RUN mkdir -p /app/private_uploads && chown tv:tv /app/private_uploads && chmod 700 /app/private_uploads
USER tv
EXPOSE 8000

# Disable URL access logging: query strings can contain applicant search values.
# Scale ECS tasks rather than multiplying DB pools indiscriminately.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log", "--no-proxy-headers"]
