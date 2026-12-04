# Generate postman/Omar-Tabsh-Sprint-II.postman_collection.json (no credentials inside)
# Omar Tabsh - 202400798
#
#   python -m scripts.omar.build_postman
#
# Tokens, the metrics token and the URLs are collection variables with EMPTY values. They are
# supplied by a local Postman environment (python -m scripts.omar.postman_environment), which is
# written to the git-ignored deploy/omar/secrets/ folder.

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "postman" / "Omar-Tabsh-Sprint-II.postman_collection.json"
OWNER = "Omar Tabsh"


def request(name, method, url, token=None, body=None, expect=200, description="", checks=(), headers=None):
    header = [{"key": k, "value": v} for k, v in (headers or {}).items()]
    item_request = {"method": method, "header": header, "url": url, "description": description,
                    "auth": {"type": "bearer", "bearer": [{"key": "token", "value": f"{{{{{token}}}}}", "type": "string"}]}
                    if token else {"type": "noauth"}}
    if body is not None:
        header.append({"key": "Content-Type", "value": "application/json"})
        item_request["body"] = {"mode": "raw", "raw": json.dumps(body, indent=2), "options": {"raw": {"language": "json"}}}
    tests = [f'pm.test("HTTP status is {expect}", () => pm.response.to.have.status({expect}));']
    if expect >= 400:
        tests.append('pm.test("Consistent error body", () => pm.expect(pm.response.json().status).to.eql("error"));')
    if expect == 500:
        tests.append('pm.test("No internal details exposed", () => { const t = pm.response.text(); '
                     'pm.expect(t).not.to.include("Traceback"); pm.expect(t).not.to.include("sqlite"); '
                     'pm.expect(pm.response.json().message).to.eql("Internal server error"); });')
    if expect == 503:
        tests.append('pm.test("Retry-After header present", () => pm.response.to.have.header("Retry-After"));')
    tests += list(checks)
    return {"name": f"{OWNER} - {name}", "request": item_request,
            "event": [{"listen": "test", "script": {"type": "text/javascript", "exec": tests}}]}


TI, LOGS, REP = "{{threats_url}}", "{{logs_url}}", "{{reports_url}}"
TI_F, LOGS_F, REP_F = "{{threats_fault_url}}", "{{logs_fault_url}}", "{{reports_fault_url}}"
INVALID_IP = {"threat_type": "IP Address", "threat_value": "999.10.10.10", "description": "Invalid address",
              "severity": "High", "source": "Postman"}

folders = [
    ("Setup - known records for persistence checks", [
        request("TI - 201 Created - known demo threat", "POST", f"{TI}/threats", "admin_token",
                {"threat_type": "Domain", "threat_value": "persistence-check.example",
                 "description": "Known record used to prove persistence across container restarts",
                 "severity": "High", "source": "Omar Tabsh demo"}, 201,
                "Creates the record that must survive a container restart (409 on later runs means it already exists)."),
        request("Audit - 201 Created - known demo log", "POST", f"{LOGS}/logs", "admin_token",
                {"user_id": 1, "action": "SPRINT2_DEMO", "description": "Known record for the persistence check",
                 "severity": "Information", "related_service": "Audit Logging"}, 201),
    ]),
    ("Threat Intelligence (Service 4) - HTTP status codes", [
        request("TI - 400 Bad Request - invalid IP address", "POST", f"{TI}/threats", "admin_token", INVALID_IP, 400,
                "Validation: 999.10.10.10 is not an IPv4/IPv6 address."),
        request("TI - 401 Unauthorized - no credentials", "GET", f"{TI}/threats", None, expect=401,
                description="No Authorization header: the caller is not authenticated."),
        request("TI - 403 Forbidden - analyst deletes a threat", "DELETE", f"{TI}/threats/1", "analyst_token", expect=403,
                description="Valid analyst token, but only administrators may delete threats."),
        request("TI - 404 Not Found - unknown threat", "GET", f"{TI}/threats/987654", "admin_token", expect=404),
        request("TI - 500 Internal Server Error - damaged schema (fault instance)", "GET", f"{TI_F}/threats", "admin_token",
                expect=500, description="Fault instance after the db-fault fixture renamed the threats table."),
        request("TI - 503 Service Unavailable - database locked (fault instance)", "GET", f"{TI_F}/threats", "admin_token",
                expect=503, description="Fault instance while the db-fault fixture holds an exclusive lock."),
        request("TI - 503 Service Unavailable - threat feed down", "POST", f"{TI}/threats/feed/import", "admin_token",
                expect=503, description="The threat-feed container is stopped: the external dependency is unavailable."),
    ]),
    ("Security Audit Logging (Service 5) - HTTP status codes", [
        request("Audit - 400 Bad Request - invalid severity", "POST", f"{LOGS}/logs", "admin_token",
                {"user_id": 1, "action": "LOGIN_FAILED", "description": "Bad severity", "severity": "Panic",
                 "related_service": "Users"}, 400),
        request("Audit - 401 Unauthorized - no credentials", "GET", f"{LOGS}/logs", None, expect=401),
        request("Audit - 403 Forbidden - auditor deletes a log", "DELETE", f"{LOGS}/logs/1", "auditor_token", expect=403,
                description="Auditors are read-only; deleting audit records is administrator-only."),
        request("Audit - 404 Not Found - unknown log", "GET", f"{LOGS}/logs/987654", "admin_token", expect=404),
        request("Audit - 500 Internal Server Error - damaged schema (fault instance)", "GET", f"{LOGS_F}/logs",
                "admin_token", expect=500),
        request("Audit - 503 Service Unavailable - database locked (fault instance)", "GET", f"{LOGS_F}/logs",
                "admin_token", expect=503),
    ]),
    ("Security Reports (Service 6) - HTTP status codes", [
        request("Reports - 400 Bad Request - unexpected query parameter", "GET", f"{REP}/reports/threats?days=7",
                "auditor_token", expect=400),
        request("Reports - 401 Unauthorized - no credentials", "GET", f"{REP}/reports/threats", None, expect=401),
        request("Reports - 403 Forbidden - analyst requests a report", "GET", f"{REP}/reports/threats", "analyst_token",
                expect=403, description="Only administrators and auditors may generate reports."),
        request("Reports - 404 Not Found - unknown report", "GET", f"{REP}/reports/forecast", "admin_token", expect=404),
        request("Reports - 500 Internal Server Error - malformed upstream data (fault instance)", "GET",
                f"{REP_F}/reports/threats", "admin_token", expect=500),
        request("Reports - 503 Service Unavailable - Users service unavailable", "GET", f"{REP}/reports/summary",
                "admin_token", expect=503, description="The Users service is not part of this deployment."),
    ]),
    ("Enhancement 1 - External threat-intelligence feed (Threat Intelligence)", [
        request("Feed - 200 preview (analyst, nothing stored)", "GET", f"{TI}/threats/feed/preview", "analyst_token",
                checks=['pm.test("8 accepted, 5 rejected, 1 duplicate", () => { const s = pm.response.json().summary; '
                        'pm.expect([s.accepted, s.rejected]).to.eql([8, 5]); });']),
        request("Feed - 201 import (admin)", "POST", f"{TI}/threats/feed/import", "admin_token", expect=201),
        request("Feed - 200 re-import (duplicates only)", "POST", f"{TI}/threats/feed/import", "admin_token",
                checks=['pm.test("Nothing imported twice", () => pm.expect(pm.response.json().summary.imported).to.eql(0));']),
        request("Feed - 403 import as analyst", "POST", f"{TI}/threats/feed/import", "analyst_token", expect=403),
        request("Feed - 503 feed too slow (timeout)", "GET", f"{TI}/threats/feed/preview", "admin_token", expect=503),
        request("Feed - 502 feed returned invalid JSON", "GET", f"{TI}/threats/feed/preview", "admin_token", expect=502),
    ]),
    ("Enhancement 2 - Operational monitoring (Audit Logging)", [
        request("Metrics - 401 without the metrics token", "GET", f"{LOGS}/metrics", None, expect=401),
        request("Metrics - 200 Prometheus metrics", "GET", f"{LOGS}/metrics", "metrics_token"),
    ]),
    ("Enhancement 3 - Circuit breaker (Security Reports)", [
        request("Breaker - 503 upstream unreachable (counts a failure)", "GET", f"{REP}/reports/threats", "admin_token",
                expect=503),
        request("Breaker - 503 circuit open (fails fast)", "GET", f"{REP}/reports/threats", "admin_token", expect=503,
                checks=['pm.test("Circuit is open", () => pm.expect(pm.response.json().errors.circuit).to.eql("open"));']),
        request("Breaker - 200 circuit states", "GET", f"{REP}/reports/circuits", "auditor_token"),
        request("Breaker - 200 recovered report", "GET", f"{REP}/reports/threats", "admin_token"),
    ]),
]

collection = {
    "info": {"name": "Omar Tabsh - Sprint II (Threat Intelligence, Audit Logging, Security Reports)",
             "description": "EECE 435L Sprint II requests for Omar Tabsh's services running in Docker "
                            "(compose.omar.yaml, compose.omar-faults.yaml). Credentials are variables; values are "
                            "supplied by a local environment and never stored here.",
             "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
    "item": [{"name": name, "item": items} for name, items in folders],
    "variable": [{"key": k, "value": v} for k, v in (
        ("threats_url", "http://127.0.0.1:15004"), ("logs_url", "http://127.0.0.1:15005"),
        ("reports_url", "http://127.0.0.1:15006"), ("threats_fault_url", "http://127.0.0.1:15104"),
        ("logs_fault_url", "http://127.0.0.1:15105"), ("reports_fault_url", "http://127.0.0.1:15106"),
        ("admin_token", ""), ("analyst_token", ""), ("auditor_token", ""), ("user_token", ""), ("metrics_token", ""))],
}

if __name__ == "__main__":
    OUTPUT.write_text(json.dumps(collection, indent=2), encoding="utf-8")
    print(f"{OUTPUT.relative_to(ROOT)}: {sum(len(items) for _, items in folders)} requests in {len(folders)} folders")
