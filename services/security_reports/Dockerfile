# Service 6 - Security Reports (Omar Tabsh) - Sprint II container image
# Build from the repository root:
#   docker build -f services/security_reports/Dockerfile -t omar-sprint2/security_reports:2.0 .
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
COPY services/security_reports/*.py services/security_reports/

RUN useradd --create-home --uid 10001 appuser
# No volume: reports are computed on request from the other services, nothing is stored
USER appuser

EXPOSE 5006
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import socket; socket.create_connection(('127.0.0.1', 5006), 2)"
CMD ["waitress-serve", "--listen=0.0.0.0:5006", "--threads=8", "--call", "services.security_reports.app:create_app"]
