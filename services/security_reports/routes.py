# Service 6 - Security Reports: REST API routes
# Omar Tabsh - 202400798

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from flask import Blueprint, current_app, request

from common.auth import require_roles
from common.omar_errors import service_unavailable
from common.responses import error, success
from common.roles import ADMIN, AUDITOR
from services.security_reports.circuit_breaker import CircuitOpenError
from services.security_reports.data_sources import DataSourceError
from services.security_reports.report_builder import ReportGenerator

reports_bp = Blueprint("reports", __name__)

# Service 6 table: Administrator and Auditor can generate all six reports.
# Analysts ("unless explicitly authorized") and Regular Users are denied.
CAN_GENERATE = (ADMIN, AUDITOR)


def _reject_query_parameters():
    """Sprint II input validation: report endpoints take no query parameters (400 if any are sent)."""
    if request.args:
        names = ", ".join(sorted(request.args))
        return error(f"Unknown query parameter(s): {names}. Report endpoints take no query parameters", 400,
                     {"parameters": sorted(request.args)})
    return None


def _fetch(client, breaker, authorization):
    if breaker is None:
        return client.fetch_all(authorization)
    return breaker.call(client.fetch_all, authorization)


def _generate(title, source_keys, builder):
    """Fetch the records from every source, then compute the report."""
    invalid = _reject_query_parameters()
    if invalid:
        return invalid
    clients = current_app.extensions["report_sources"]
    breakers = current_app.extensions.get("report_breakers", {})
    authorization = request.headers.get("Authorization", "")
    jobs = [(clients[key], breakers.get(key)) for key in source_keys]
    try:
        if len(jobs) == 1:
            results = [_fetch(*jobs[0], authorization)]
        else:
            # Sprint II optimization: the sources are independent, so they are fetched
            # concurrently. Results are read back in source order, so the first failing
            # source (in that order) is the one reported, as in Sprint I.
            with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
                futures = [pool.submit(_fetch, client, breaker, authorization) for client, breaker in jobs]
                results = [future.result() for future in futures]
    except CircuitOpenError as exc:
        return service_unavailable(
            f"Could not generate the {title}: the {exc.name} service is temporarily unavailable "
            f"(circuit open, failing fast). Retry after {exc.retry_after} seconds",
            exc.retry_after, {"source": exc.name, "circuit": "open"})
    except DataSourceError as exc:
        message = f"Could not generate the {title}: {exc}"
        if exc.status_code == 503:
            return service_unavailable(message, 10, {"source": exc.source_name})
        return error(message, exc.status_code, {"source": exc.source_name})

    report = builder(**dict(zip(source_keys, results)))
    report["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    report["data_sources"] = [clients[key].describe() for key in source_keys]
    return success(report, f"{title} generated successfully")


# Circuit Breaker Status (Sprint II) - route developed by Omar Tabsh
@reports_bp.get("/reports/circuits")
@require_roles(*CAN_GENERATE)
def circuit_status():
    invalid = _reject_query_parameters()
    if invalid:
        return invalid
    clients = current_app.extensions["report_sources"]
    breakers = current_app.extensions.get("report_breakers", {})
    return success({key: {"service": clients[key].name, **breaker.snapshot()}
                    for key, breaker in breakers.items()})


# Generate Security Summary Report - route developed by Omar Tabsh
@reports_bp.get("/reports/summary")
@require_roles(*CAN_GENERATE)
def summary_report():
    return _generate("Security Summary Report", ("users", "assets", "incidents", "threats"),
                     ReportGenerator.summary)


# Generate Incident Report - route developed by Omar Tabsh
@reports_bp.get("/reports/incidents")
@require_roles(*CAN_GENERATE)
def incident_report():
    return _generate("Incident Report", ("incidents",), ReportGenerator.incidents)


# Generate Asset Report - route developed by Omar Tabsh
@reports_bp.get("/reports/assets")
@require_roles(*CAN_GENERATE)
def asset_report():
    return _generate("Asset Report", ("assets",), ReportGenerator.assets)


# Generate Threat Report - route developed by Omar Tabsh
@reports_bp.get("/reports/threats")
@require_roles(*CAN_GENERATE)
def threat_report():
    return _generate("Threat Report", ("threats",), ReportGenerator.threats)


# Generate Vulnerability Report - route developed by Omar Tabsh
@reports_bp.get("/reports/vulnerabilities")
@require_roles(*CAN_GENERATE)
def vulnerability_report():
    return _generate("Vulnerability Report", ("vulnerabilities",), ReportGenerator.vulnerabilities)


# Generate Activity Report - route developed by Omar Tabsh
@reports_bp.get("/reports/activity")
@require_roles(*CAN_GENERATE)
def activity_report():
    return _generate("Activity Report", ("logs",), ReportGenerator.activity)
