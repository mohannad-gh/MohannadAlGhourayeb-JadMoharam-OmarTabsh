FROM python:3.12-slim
WORKDIR /app
COPY requirements-jad.txt .
RUN pip install --no-cache-dir -r requirements-jad.txt
COPY common common
COPY services/__init__.py services/__init__.py
COPY services/audit_logging services/audit_logging
COPY scripts/seed_jad_demo.py scripts/seed_jad_demo.py
