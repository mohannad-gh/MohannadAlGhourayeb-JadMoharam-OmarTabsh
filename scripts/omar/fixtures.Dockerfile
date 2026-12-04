# Demonstration fixtures for Omar Tabsh's Sprint II Docker demo (never part of a service image):
#   mock threat-intelligence feed (synthetic data), malformed-upstream fixture, database fault fixture
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir Flask==3.1.3 waitress==3.0.2
COPY scripts/__init__.py scripts/__init__.py
COPY scripts/omar/__init__.py scripts/omar/mock_threat_feed.py scripts/omar/feed_fixture.json scripts/omar/fault_upstream.py scripts/omar/db_fault.py scripts/omar/
RUN useradd --uid 10002 fixture
USER fixture
EXPOSE 8080
CMD ["python", "-m", "scripts.omar.mock_threat_feed", "--host", "0.0.0.0", "--port", "8080"]
