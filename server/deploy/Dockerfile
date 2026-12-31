FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DB_PATH=/data/lbsb_server.db

RUN pip install --no-cache-dir \
    fastapi \
    "uvicorn[standard]" \
    pydantic \
    PyJWT \
    "passlib[bcrypt]" \
    websockets \
    requests

COPY server/ ./server/

RUN mkdir -p /data

EXPOSE 8000

CMD ["uvicorn", "server.auth_sync_server:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
