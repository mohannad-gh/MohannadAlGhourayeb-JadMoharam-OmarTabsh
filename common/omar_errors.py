# Sprint II error handling for Omar Tabsh's services (Threat Intelligence, Audit Logging, Security Reports)
# Omar Tabsh - 202400798
#
# configure_app() already turns every HTTPException into JSON. This module adds the two
# server-side cases the Sprint II brief requires:
#   503 - a dependency (here: the SQLite database) is temporarily unavailable: locked, busy or
#         impossible to open. The client may retry, so the response carries Retry-After.
#   500 - any other unexpected exception. The body only says "Internal server error" plus a
#         random reference; the exception text and stack trace stay in the server log.
# It is installed only by Omar Tabsh's three services, so other services keep their own handlers.

import logging
import os
import sqlite3
import sys
import time
import uuid

from flask import g, request

from common.responses import error

DATABASE_RETRY_AFTER_SECONDS = 5
_UNAVAILABLE_MARKERS = ("database is locked", "database is busy", "unable to open database", "disk i/o error")


def is_database_unavailable(exc):
    message = str(exc).lower()
    return any(marker in message for marker in _UNAVAILABLE_MARKERS)


def service_unavailable(message, retry_after=DATABASE_RETRY_AFTER_SECONDS, errors=None):
    response, status = error(message, 503, errors)
    response.headers["Retry-After"] = str(retry_after)
    return response, status


def internal_error(app, exc):
    reference = uuid.uuid4().hex[:12]
    app.logger.error("Unhandled error reference=%s", reference, exc_info=exc)
    response, status = error("Internal server error", 500, {"reference": reference})
    return response, status


def install_error_handlers(app):
    """Register the 503/500 handlers on one of Omar Tabsh's Flask apps (after configure_app)."""

    @app.errorhandler(sqlite3.OperationalError)
    def database_error(exc):
        if is_database_unavailable(exc):
            app.logger.warning("Database temporarily unavailable: %s", exc)
            return service_unavailable("The service database is temporarily unavailable. Retry shortly")
        return internal_error(app, exc)

    @app.errorhandler(Exception)
    def unexpected_error(exc):
        return internal_error(app, exc)

    if os.environ.get("ACCESS_LOG") == "1":
        install_access_log(app)


def install_access_log(app):
    """One stdout line per request (method, path, status, duration) so `docker logs` shows traffic.

    Query strings and headers (which may hold tokens) are never logged.
    """
    logger = logging.getLogger(f"access.{app.config.get('SERVICE_NAME', 'service')}")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(asctime)s %(name)s %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    app.logger.setLevel(logging.INFO)

    @app.before_request
    def start_clock():
        g.access_started = time.perf_counter()

    @app.after_request
    def log_request(response):
        started = g.get("access_started")
        elapsed = (time.perf_counter() - started) * 1000 if started else 0.0
        logger.info("%s %s -> %s (%.1f ms)", request.method, request.path, response.status_code, elapsed)
        return response
