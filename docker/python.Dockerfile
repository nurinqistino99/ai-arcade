# One recipe for the four Python services (gateway, mystery, kitchen, quiz). docker-compose.yml picks the
# service with SERVICE and its port with PORT, for example: SERVICE=kitchen PORT=8302.
# Build from the repository folder, because every service also needs shared/ and harness/.
FROM python:3.12-slim

ARG SERVICE
ARG PORT
ENV SERVICE=${SERVICE} PORT=${PORT} \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app/shared:/app/harness

WORKDIR /app
# The libraries first: Docker keeps this slow step and redoes it only when requirements.txt changes.
COPY ${SERVICE}/requirements.txt ${SERVICE}/requirements.txt
RUN pip install -r ${SERVICE}/requirements.txt

COPY shared shared
COPY harness harness
COPY ${SERVICE} ${SERVICE}

# An ordinary user, not root. /data keeps saved games, /run/arcade-keys the secrets made by the "keys" service.
RUN useradd --create-home --uid 10001 arcade \
    && mkdir -p /data /run/arcade-keys \
    && chown arcade:arcade /data /run/arcade-keys
USER arcade
WORKDIR /app/${SERVICE}
EXPOSE ${PORT}
CMD ["sh", "-c", "exec python -m uvicorn main:app --host 0.0.0.0 --port $PORT --no-access-log"]
