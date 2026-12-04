FROM python:3.12-slim
WORKDIR /app
COPY requirements-jad.txt .
RUN pip install --no-cache-dir -r requirements-jad.txt
COPY common/ common/
COPY database/schema_jad_moharam.sql database/schema_jad_moharam.sql
COPY services/__init__.py services/__init__.py
COPY services/incidents/ services/incidents/
EXPOSE 5003
CMD ["waitress-serve", "--listen=0.0.0.0:5003", "--call", "services.incidents.app:create_app"]
