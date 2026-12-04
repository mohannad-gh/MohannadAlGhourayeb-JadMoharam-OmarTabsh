# Sprint II tests - Service 6 Security Reports (Omar Tabsh)
# Circuit breaker states, bounded timeouts, concurrent fetching and status codes.

import time

import pytest
from flask import Flask, jsonify

from common.roles import ADMIN, ANALYST, AUDITOR, USER
from services.security_reports.app import create_app
from services.security_reports.circuit_breaker import CLOSED, HALF_OPEN, OPEN, CircuitBreaker, CircuitOpenError
from services.security_reports.data_sources import DataSourceError
from services.security_reports.report_builder import ReportGenerator


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def failing():
    raise DataSourceError("Asset Management", "down", 503)


def upstream_app(records, status=200, delay=0.0):
    """A minimal upstream service that answers GET on any path."""
    app = Flask("upstream")
    state = {"records": records, "status": status, "delay": delay, "calls": 0}

    @app.get("/<path:_path>")
    def answer(_path):
        state["calls"] += 1
        time.sleep(state["delay"])
        return jsonify({"status": "success", "data": state["records"]}), state["status"]

    app.state = state
    return app


# ---------- the breaker itself (controlled clock) ----------

class TestCircuitBreaker:
    def make(self, clock, threshold=3, reset=10):
        return CircuitBreaker("Assets", threshold, reset, clock=clock,
                              is_failure=lambda exc: isinstance(exc, DataSourceError) and exc.is_dependency_failure)

    def test_opens_after_threshold_and_fails_fast(self):
        clock = FakeClock()
        breaker = self.make(clock)
        for _ in range(3):
            with pytest.raises(DataSourceError):
                breaker.call(failing)
        assert breaker.state == OPEN
        calls = []
        with pytest.raises(CircuitOpenError) as caught:
            breaker.call(lambda: calls.append(1))
        assert calls == [] and caught.value.retry_after == 10

    def test_success_resets_the_failure_count(self):
        breaker = self.make(FakeClock())
        for _ in range(2):
            with pytest.raises(DataSourceError):
                breaker.call(failing)
        assert breaker.call(lambda: "ok") == "ok"
        with pytest.raises(DataSourceError):
            breaker.call(failing)
        assert breaker.state == CLOSED and breaker.snapshot()["consecutive_failures"] == 1

    def test_half_open_allows_one_trial_then_closes(self):
        clock = FakeClock()
        breaker = self.make(clock, threshold=1)
        with pytest.raises(DataSourceError):
            breaker.call(failing)
        clock.now += 9.9
        assert breaker.state == OPEN and breaker.snapshot()["retry_after_seconds"] == 1
        clock.now += 0.1
        assert breaker.state == HALF_OPEN
        assert breaker.call(lambda: "recovered") == "recovered"
        assert breaker.state == CLOSED
        assert [state for state, _ in breaker.transitions] == [OPEN, HALF_OPEN, CLOSED]

    def test_failed_trial_reopens_for_a_full_period(self):
        clock = FakeClock()
        breaker = self.make(clock, threshold=1)
        with pytest.raises(DataSourceError):
            breaker.call(failing)
        clock.now += 10
        with pytest.raises(DataSourceError):
            breaker.call(failing)
        assert breaker.state == OPEN and breaker.snapshot()["retry_after_seconds"] == 10

    def test_client_errors_do_not_open_the_circuit(self):
        breaker = self.make(FakeClock(), threshold=1)
        for _ in range(5):
            with pytest.raises(DataSourceError):
                breaker.call(lambda: (_ for _ in ()).throw(DataSourceError("Users", "403", 502, 403)))
        assert breaker.state == CLOSED

    @pytest.mark.parametrize("threshold, reset", [(0, 5), (3, 0), (3, -1)])
    def test_invalid_settings(self, threshold, reset):
        with pytest.raises(ValueError):
            CircuitBreaker("x", threshold, reset)


# ---------- the breaker in the running service ----------

@pytest.fixture
def make_reports(audit):
    def build(urls, **overrides):
        config = {"AUDIT_HOOK": audit, "TESTING": True, "SERVICE_URLS": urls, "REPORT_UPSTREAM_TIMEOUT": 0.5,
                  "BREAKER_FAILURE_THRESHOLD": 3, "BREAKER_RESET_SECONDS": 1.0, **overrides}
        return create_app(config).test_client()
    return build


class TestBreakerInTheService:
    def test_open_half_open_closed_cycle(self, make_reports, live_server, unused_url, auth):
        client = make_reports({"threats": unused_url})
        for _ in range(3):
            assert client.get("/reports/threats", headers=auth(ADMIN)).status_code == 503
        started = time.perf_counter()
        fast = client.get("/reports/threats", headers=auth(ADMIN))
        assert time.perf_counter() - started < 0.2              # no network wait while open
        assert fast.status_code == 503 and fast.json["errors"]["circuit"] == "open"
        assert int(fast.headers["Retry-After"]) >= 1
        assert client.get("/reports/circuits", headers=auth(AUDITOR)).json["data"]["threats"]["state"] == OPEN

        upstream = live_server(upstream_app([{"threat_id": 1, "threat_type": "Domain", "severity": "High"}]))
        client.application.extensions["report_sources"]["threats"].url = upstream.url + "/threats"
        time.sleep(1.05)                                        # reset timeout -> half open
        assert client.get("/reports/circuits", headers=auth(ADMIN)).json["data"]["threats"]["state"] == HALF_OPEN
        recovered = client.get("/reports/threats", headers=auth(ADMIN))
        assert recovered.status_code == 200 and recovered.json["data"]["total_threats"] == 1
        assert client.get("/reports/circuits", headers=auth(ADMIN)).json["data"]["threats"]["state"] == CLOSED

    def test_slow_upstream_is_cut_by_the_timeout(self, make_reports, live_server, auth):
        slow = live_server(upstream_app([], delay=2.0))
        client = make_reports({"logs": slow.url})
        started = time.perf_counter()
        response = client.get("/reports/activity", headers=auth(ADMIN))
        assert response.status_code == 503 and "within 0.5 seconds" in response.json["message"]
        assert time.perf_counter() - started < 1.5

    def test_upstream_5xx_is_502_and_counts_as_failure(self, make_reports, live_server, auth):
        broken = live_server(upstream_app([], status=500))
        client = make_reports({"incidents": broken.url}, BREAKER_FAILURE_THRESHOLD=2)
        assert client.get("/reports/incidents", headers=auth(ADMIN)).status_code == 502
        assert client.get("/reports/incidents", headers=auth(ADMIN)).status_code == 502
        assert client.get("/reports/incidents", headers=auth(ADMIN)).json["errors"]["circuit"] == "open"

    def test_upstream_403_never_opens_the_circuit(self, make_reports, live_server, auth):
        denying = live_server(upstream_app([], status=403))
        client = make_reports({"assets": denying.url}, BREAKER_FAILURE_THRESHOLD=1)
        for _ in range(3):
            assert client.get("/reports/assets", headers=auth(ADMIN)).status_code == 502
        assert client.get("/reports/circuits", headers=auth(ADMIN)).json["data"]["assets"]["state"] == CLOSED


# ---------- concurrent fetching gives the same report ----------

def test_concurrent_summary_matches_sequential_builder(make_reports, live_server, auth):
    data = {
        "users": [{"id": i} for i in range(5)],
        "assets": [{"id": i, "asset_type": "Server"} for i in range(3)],
        "incidents": [{"status": s} for s in ("Open", "Closed", "Mitigated", "Under Investigation")],
        "threats": [{"severity": s} for s in ("Critical", "Low", "Critical")],
    }
    urls = {name: live_server(upstream_app(records, delay=0.2)).url for name, records in data.items()}
    client = make_reports(urls, REPORT_UPSTREAM_TIMEOUT=2)
    started = time.perf_counter()
    response = client.get("/reports/summary", headers=auth(ADMIN))
    elapsed = time.perf_counter() - started
    report = response.json["data"]
    expected = ReportGenerator.summary(**data)
    assert {key: report[key] for key in expected} == expected
    assert elapsed < 0.6                                         # 4 x 0.2 s sequentially would be 0.8 s


def test_first_failing_source_in_order_is_reported(make_reports, live_server, unused_url, auth):
    ok = live_server(upstream_app([])).url
    client = make_reports({"users": ok, "assets": unused_url, "incidents": unused_url, "threats": ok})
    response = client.get("/reports/summary", headers=auth(ADMIN))
    assert response.status_code == 503 and response.json["errors"]["source"] == "Asset Management"


# ---------- status codes ----------

class TestStatusCodes:
    @pytest.mark.parametrize("path", ["/reports/summary?days=7", "/reports/activity?user=1&x=2", "/reports/circuits?a=b"])
    def test_400_unexpected_query_parameters(self, make_reports, auth, path):
        response = make_reports({}).get(path, headers=auth(AUDITOR))
        assert response.status_code == 400
        assert "Report endpoints take no query parameters" in response.json["message"]

    def test_authentication_is_checked_before_validation(self, make_reports, auth):
        client = make_reports({})
        assert client.get("/reports/summary?days=7").status_code == 401
        assert client.get("/reports/summary?days=7", headers=auth(USER)).status_code == 403

    def test_401_403_404(self, make_reports, auth):
        client = make_reports({})
        assert client.get("/reports/summary").status_code == 401
        assert client.get("/reports/summary", headers=auth(ANALYST)).status_code == 403
        assert client.get("/reports/circuits", headers=auth(USER)).status_code == 403
        assert client.get("/reports/unknown", headers=auth(ADMIN)).status_code == 404

    def test_500_hides_internal_details(self, make_reports, live_server, auth, monkeypatch):
        upstream = live_server(upstream_app([{"action": "LOGIN_FAILED"}]))
        client = make_reports({"logs": upstream.url})

        def broken_builder(logs):
            raise ZeroDivisionError("division in internal aggregation")
        monkeypatch.setattr(ReportGenerator, "activity", staticmethod(broken_builder))
        response = client.get("/reports/activity", headers=auth(ADMIN))
        assert response.status_code == 500 and response.json["message"] == "Internal server error"
        assert "aggregation" not in response.get_data(as_text=True)
