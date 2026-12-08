# syntax=docker/dockerfile:1.7
# The application image (architecture §17.1): gunicorn and Flask serving the API and the built
# single-page app. The same image runs `migrate` (Alembic), `ops` (the purge protocol loop)
# and, on staging, the collector (`argos-staging`). Built for x86-64 and ARM (§17.2a):
#   docker buildx build --platform linux/amd64,linux/arm64 -f deploy/images/app.Dockerfile .
# Base images are pinned by digest; update them deliberately.

FROM node:24.23.0-bookworm-slim@sha256:f3690d9da7fcdea20facb2f14f08cbd0f6e442164d8b4bae44f11e850597b48f AS spa
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.13.18-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3 AS app
# ssh and rsync serve only the staging collector; nothing on production uses them.
RUN apt-get update \
 && apt-get install -y --no-install-recommends openssh-client rsync \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --system --gid 10001 argos \
 && useradd --system --uid 10001 --gid 10001 --home-dir /nonexistent --shell /usr/sbin/nologin argos
WORKDIR /opt/argos
COPY backend/pyproject.toml ./
COPY backend/src ./src
RUN pip install --no-cache-dir --root-user-action=ignore . && rm -rf src build
COPY backend/alembic.ini ./
COPY backend/migrations ./migrations
COPY --from=spa /src/frontend/dist ./spa
ENV ARGOS_SPA_DIR=/opt/argos/spa \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/opt/argos
USER 10001:10001
EXPOSE 8000
# --preload: the factory, and with it the purge-ledger replay and restore gate, runs once
# before the workers fork. Core dumps off and no new privileges are set in Compose (§17.1).
CMD ["gunicorn", "--preload", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120", \
     "--forwarded-allow-ips", "*", "argos.api:create_app()"]
