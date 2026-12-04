# Service 4 - Threat Intelligence (Omar Tabsh) - Sprint II container image
# Build from the repository root:
#   docker build -f services/threat_intelligence/Dockerfile -t omar-sprint2/threat_intelligence:2.0 .
# No secret is stored in the image: JWT_SECRET_KEY and SERVICE_API_KEY (or their *_FILE
# variants pointing at mounted secret files) must be supplied when the container starts.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    REQUIRE_SECRETS=1

WORKDIR /app
COPY requirements-omar.txt .
RUN pip install --no-cache-dir -r requirements-omar.txt

COPY common/__init__.py common/app_setup.py common/audit_client.py common/audit_events.py common/auth.py \
     common/config.py common/database.py common/omar_errors.py common/responses.py common/roles.py common/
COPY services/__init__.py services/__init__.py
COPY services/threat_intelligence/*.py services/threat_intelligence/

RUN useradd --create-home --uid 10001 appuser
RUN mkdir /data && chown appuser /data
VOLUME ["/data"]
ENV DATABASE_PATH=/data/threat_intelligence.sqlite
USER appuser

EXPOSE 5004
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import socket; socket.create_connection(('127.0.0.1', 5004), 2)"
CMD ["waitress-serve", "--listen=0.0.0.0:5004", "--threads=8", "--call", "services.threat_intelligence.app:create_app"]
