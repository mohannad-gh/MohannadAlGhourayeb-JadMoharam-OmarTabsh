# Service 6 - Security Reports Service (port 5006)
# Omar Tabsh - 202400798
#
# Run from the project root:   python -m services.security_reports.app
# This service has no table of its own: every report is computed on request
# from the live data of the other services.
# Production (Docker):         waitress-serve --call services.security_reports.app:create_app

import os

from flask import Flask

from common import config
from common.app_setup import configure_app
from common.audit_events import REPORTS_SERVICE
from common.omar_errors import install_error_handlers
from services.security_reports.circuit_breaker import CircuitBreaker
from services.security_reports.data_sources import DEFAULT_TIMEOUT_SECONDS, DataSourceError, build_clients
from services.security_reports.routes import reports_bp

DEVELOPER = "Omar Tabsh"


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.update(
        SERVICE_NAME=REPORTS_SERVICE,
        AUDIT_HOOK=None,
        LOGS_SERVICE_URL=None,
        SERVICE_URLS={},          # e.g. {"users": "http://127.0.0.1:5001"} to override a source URL
        # Sprint II: bounded upstream timeout and circuit breaker settings
        REPORT_UPSTREAM_TIMEOUT=float(os.environ.get("REPORT_UPSTREAM_TIMEOUT", DEFAULT_TIMEOUT_SECONDS)),
        BREAKER_FAILURE_THRESHOLD=int(os.environ.get("BREAKER_FAILURE_THRESHOLD", "3")),
        BREAKER_RESET_SECONDS=float(os.environ.get("BREAKER_RESET_SECONDS", "15")),
    )
    app.config.update(overrides or {})

    clients = build_clients(app.config["SERVICE_URLS"], app.config["REPORT_UPSTREAM_TIMEOUT"])
    app.extensions["report_sources"] = clients
    app.extensions["report_breakers"] = {
        key: CircuitBreaker(client.name, app.config["BREAKER_FAILURE_THRESHOLD"], app.config["BREAKER_RESET_SECONDS"],
                            is_failure=lambda exc: isinstance(exc, DataSourceError) and exc.is_dependency_failure)
        for key, client in clients.items()}

    app.register_blueprint(reports_bp, url_prefix=config.TABSH_ROUTE_PREFIX or None)
    configure_app(app, DEVELOPER)
    install_error_handlers(app)
    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=config.SERVICE_PORTS["reports"])
