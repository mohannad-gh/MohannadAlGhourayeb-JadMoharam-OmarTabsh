# Service 5 - Security Audit Logging: Sprint II enhancement "Operational Monitoring Dashboard"
# Omar Tabsh - 202400798
#
# Exposes operational indicators in Prometheus format at GET /metrics. Prometheus scrapes them
# and Grafana draws the dashboard (monitoring/grafana/dashboards/audit-logging.json).
#
#   audit_http_requests_total{method,endpoint,status}  request volume and error rates
#   audit_http_request_duration_seconds{endpoint}      latency histogram (p50/p95 in Grafana)
#   audit_records_created_total{severity,service}      audit events written, by severity
#   audit_access_denied_total{status}                  401/403 rejections
#   audit_records_stored                               rows currently in the logs table
#
# /metrics is protected by a separate METRICS_TOKEN (bearer). If it is not configured the
# endpoint is disabled (404), so metrics are never published by accident.

import hmac
import os
import time

from flask import Blueprint, Response, current_app, g, request
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Gauge, Histogram, generate_latest

from common.responses import error

LATENCY_BUCKETS = (0.002, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5)


class AuditMetrics:
    def __init__(self, repository):
        self.registry = CollectorRegistry()
        self.requests = Counter("audit_http_requests_total", "HTTP requests handled by the Audit Logging service",
                                ["method", "endpoint", "status"], registry=self.registry)
        self.latency = Histogram("audit_http_request_duration_seconds", "Audit Logging request latency",
                                 ["endpoint"], buckets=LATENCY_BUCKETS, registry=self.registry)
        self.records = Counter("audit_records_created_total", "Audit records stored",
                               ["severity", "service"], registry=self.registry)
        self.denied = Counter("audit_access_denied_total", "Requests rejected with 401 or 403",
                              ["status"], registry=self.registry)
        stored = Gauge("audit_records_stored", "Audit records currently stored", registry=self.registry)
        stored.set_function(repository.count)
        repository.on_created = self.record_created

    def record_created(self, record):
        self.records.labels(record["severity"], record["related_service"]).inc()

    def install(self, app):
        @app.before_request
        def start_timer():
            g.metrics_started = time.perf_counter()

        @app.after_request
        def observe(response):
            # The route template (e.g. /logs/<log_id>) keeps the number of label values small
            endpoint = request.url_rule.rule if request.url_rule else "unmatched"
            if endpoint.endswith("/metrics"):
                return response
            started = g.get("metrics_started")
            if started is not None:
                self.latency.labels(endpoint).observe(time.perf_counter() - started)
            self.requests.labels(request.method, endpoint, str(response.status_code)).inc()
            if response.status_code in (401, 403):
                self.denied.labels(str(response.status_code)).inc()
            return response


metrics_bp = Blueprint("audit_metrics", __name__)


# Prometheus scrape endpoint - route developed by Omar Tabsh
@metrics_bp.get("/metrics")
def metrics():
    token = current_app.config.get("METRICS_TOKEN") or os.environ.get("METRICS_TOKEN", "")
    if not token:
        return error("Metrics are disabled on this deployment", 404)
    supplied = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if not hmac.compare_digest(supplied, token):
        return error("Missing or invalid metrics token", 401)
    registry = current_app.extensions["audit_metrics"].registry
    return Response(generate_latest(registry), content_type=CONTENT_TYPE_LATEST)
