# Sprint II tests - Service 5 Security Audit Logging (Omar Tabsh)
# Immutability, the optimized date search, the monitoring metrics enhancement and status codes.

import sqlite3

import pytest

from common import config
from common.roles import ADMIN, ANALYST, AUDITOR, USER
from services.audit_logging.app import create_app
from services.audit_logging.models import LogValidator, ValidationError
from services.audit_logging.repository import AuditLogRepository

SERVICE = {config.SERVICE_KEY_HEADER: config.SERVICE_API_KEY}
METRICS_TOKEN = "test-metrics-token"


def event(**overrides):
    body = {"user_id": 7, "action": "LOGIN_FAILED", "description": "Wrong password for 'jdoe'",
            "severity": "Warning", "related_service": "Users"}
    return {**body, **overrides}


@pytest.fixture
def client(db_path):
    return create_app({"DATABASE_PATH": db_path, "TESTING": True, "METRICS_TOKEN": METRICS_TOKEN}).test_client()


@pytest.fixture
def seeded(db_path):
    """Rows at the edges of calendar days, inserted directly with fixed timestamps."""
    repo = AuditLogRepository(db_path)
    repo.create_table()
    stamps = ["2026-11-30 23:59:59", "2026-12-01 00:00:00", "2026-12-01 12:30:00", "2026-12-01 23:59:59",
              "2026-12-02 00:00:00", "2026-12-03 08:00:00"]
    with sqlite3.connect(db_path) as conn:
        for index, stamp in enumerate(stamps):
            conn.execute("INSERT INTO logs (user_id, action, description, timestamp, severity, related_service) "
                         "VALUES (?, 'LOGIN_SUCCESS', ?, ?, 'Information', 'Users')", (index + 1, f"row {index}", stamp))
    return repo


class TestDateSearchOptimization:
    @pytest.mark.parametrize("filters, expected_users", [
        ({"date": "2026-12-01"}, {2, 3, 4}),
        ({"date_from": "2026-12-01"}, {2, 3, 4, 5, 6}),
        ({"date_to": "2026-12-01"}, {1, 2, 3, 4}),
        ({"date_from": "2026-12-01", "date_to": "2026-12-02"}, {2, 3, 4, 5}),
        ({"date": "2026-01-01"}, set()),
    ])
    def test_day_boundaries(self, seeded, filters, expected_users):
        assert {log["user_id"] for log in seeded.search(**filters)} == expected_users

    @pytest.mark.parametrize("day", ["2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03"])
    def test_same_rows_as_the_sprint1_substr_query(self, seeded, db_path, day):
        with sqlite3.connect(db_path) as conn:
            sprint1 = [r[0] for r in conn.execute(
                "SELECT log_id FROM logs WHERE substr(timestamp, 1, 10) = ? ORDER BY log_id DESC", (day,))]
        assert [log["log_id"] for log in seeded.search(date=day)] == sprint1

    def test_query_plan_uses_the_timestamp_index(self, seeded, db_path):
        with sqlite3.connect(db_path) as conn:
            plan = " ".join(row[3] for row in conn.execute(
                "EXPLAIN QUERY PLAN SELECT * FROM logs WHERE timestamp >= ? AND timestamp < ?",
                ("2026-12-01 00:00:00", "2026-12-02 00:00:00")))
            old_plan = " ".join(row[3] for row in conn.execute(
                "EXPLAIN QUERY PLAN SELECT * FROM logs WHERE substr(timestamp, 1, 10) = ?", ("2026-12-01",)))
        assert "idx_logs_timestamp" in plan
        assert old_plan.startswith("SCAN")

    def test_month_end_rollover(self, db_path):
        from services.audit_logging.repository import _next_day
        assert _next_day("2026-12-31") == "2027-01-01"
        assert _next_day("2028-02-28") == "2028-02-29"


class TestValidationAndImmutability:
    @pytest.mark.parametrize("field, value", [("severity", "Panic"), ("action", "lower case!"), ("user_id", 0),
                                              ("user_id", True), ("related_service", "Mars")])
    def test_validator_rejects(self, field, value):
        with pytest.raises(ValidationError) as caught:
            LogValidator.validate_new(event(**{field: value}))
        assert field in caught.value.errors

    def test_database_trigger_blocks_updates(self, client, db_path):
        client.post("/logs", json=event(), headers=SERVICE)
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            with sqlite3.connect(db_path) as conn:
                conn.execute("UPDATE logs SET description = 'tampered' WHERE log_id = 1")

    def test_put_and_patch_are_405_and_keep_the_original(self, client, auth):
        log_id = client.post("/logs", json=event(), headers=SERVICE).json["data"]["log_id"]
        assert client.put(f"/logs/{log_id}", json={"description": "x"}, headers=auth(ADMIN)).status_code == 405
        assert client.patch(f"/logs/{log_id}", json={}, headers=auth(ADMIN)).status_code == 405
        original = client.get(f"/logs/{log_id}", headers=auth(ADMIN)).json["data"]
        assert original["description"] == "Wrong password for 'jdoe'"


class TestMetrics:
    def scrape(self, client, token=METRICS_TOKEN):
        return client.get("/metrics", headers={"Authorization": f"Bearer {token}"})

    def test_metrics_disabled_without_token(self, db_path):
        client = create_app({"DATABASE_PATH": db_path, "TESTING": True, "METRICS_TOKEN": ""}).test_client()
        assert client.get("/metrics").status_code == 404

    @pytest.mark.parametrize("token", ["wrong", ""])
    def test_metrics_need_the_metrics_token(self, client, token):
        assert self.scrape(client, token).status_code == 401

    def test_metrics_follow_real_traffic(self, client, auth):
        for severity in ("Warning", "Warning", "Critical"):
            assert client.post("/logs", json=event(severity=severity), headers=SERVICE).status_code == 201
        client.get("/logs", headers=auth(USER))            # 403, also stored as UNAUTHORIZED_ACCESS
        client.get("/logs/1", headers=auth(ANALYST))
        client.get("/logs/999", headers=auth(AUDITOR))     # 404
        text = self.scrape(client).get_data(as_text=True)
        assert 'audit_http_requests_total{endpoint="/logs",method="POST",status="201"} 3.0' in text
        assert 'audit_http_requests_total{endpoint="/logs/<log_id>",method="GET",status="404"} 1.0' in text
        assert 'audit_access_denied_total{status="403"} 1.0' in text
        assert 'audit_records_created_total{service="Users",severity="Warning"} 2.0' in text
        assert 'audit_records_created_total{service="Audit Logging",severity="Warning"} 1.0' in text
        assert "audit_records_stored 4.0" in text
        assert 'audit_http_request_duration_seconds_count{endpoint="/logs"}' in text
        assert "/metrics" not in text.split("audit_http_requests_total")[-1]


class TestStatusCodes:
    def test_400_401_403_404(self, client, auth):
        assert client.post("/logs", json=event(severity="Panic"), headers=SERVICE).status_code == 400
        assert client.post("/logs", data="not json", headers=SERVICE).status_code == 400
        assert client.get("/logs").status_code == 401
        assert client.post("/logs", json=event(), headers={config.SERVICE_KEY_HEADER: "forged"}).status_code == 401
        assert client.delete("/logs/1", headers=auth(AUDITOR)).status_code == 403
        assert client.get("/logs/31337", headers=auth(ADMIN)).status_code == 404

    def test_500_hides_internal_details(self, client, auth, monkeypatch):
        def explode(**_filters):
            raise KeyError("internal column map")
        monkeypatch.setattr(client.application.extensions["log_repository"], "search", explode)
        response = client.get("/logs/search?severity=Warning", headers=auth(ADMIN))
        assert response.status_code == 500
        assert response.json["message"] == "Internal server error"
        assert "column map" not in response.get_data(as_text=True)

    def test_503_when_database_is_locked(self, client, locked_database, auth):
        response = client.get("/logs", headers=auth(AUDITOR))
        assert response.status_code == 503 and response.headers["Retry-After"] == "5"
