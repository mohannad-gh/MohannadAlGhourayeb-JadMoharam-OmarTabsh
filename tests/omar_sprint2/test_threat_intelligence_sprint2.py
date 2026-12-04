# Sprint II tests - Service 4 Threat Intelligence (Omar Tabsh)
# Business rules, the optimized repository, the external feed enhancement and 400/401/403/404/500/503.

import json
import sqlite3
import time

import pytest

from common.roles import ADMIN, ANALYST, AUDITOR, USER
from scripts.omar.mock_threat_feed import create_app as create_feed_app
from services.threat_intelligence.app import create_app
from services.threat_intelligence.feed import (
    MAX_INDICATORS, FeedFormatError, FeedUnavailableError, ThreatFeedClient, clean_text, normalize_feed, severity_for)
from services.threat_intelligence.repository import DuplicateThreatError, ThreatRepository

DOMAIN = {"threat_type": "Domain", "threat_value": "phish-portal.example", "description": "Phishing page",
          "severity": "High", "source": "Sprint II test"}


@pytest.fixture
def feed(live_server):
    """A real HTTP mock feed with a switchable fault mode."""
    app = create_feed_app(slow_seconds=3)
    server = live_server(app)
    server.set_mode = lambda mode: app.test_client().post("/control/mode", json={"mode": mode})
    server.feed_url = server.url + "/feeds/indicators.json"
    return server


@pytest.fixture
def make_client(db_path, audit):
    def build(**overrides):
        config = {"DATABASE_PATH": db_path, "AUDIT_HOOK": audit, "TESTING": True, **overrides}
        return create_app(config).test_client()
    return build


@pytest.fixture
def client(make_client):
    return make_client()


# ---------- repository (Sprint II optimization keeps the same results) ----------

class TestRepository:
    def test_add_returns_exactly_what_is_stored(self, db_path):
        repo = ThreatRepository(db_path)
        repo.create_table()
        created = repo.add({**DOMAIN})
        assert created == repo.get_by_id(created["threat_id"])
        assert created["last_updated"] is None

    def test_duplicate_raises_with_existing_id(self, db_path):
        repo = ThreatRepository(db_path)
        repo.create_table()
        first = repo.add({**DOMAIN})
        with pytest.raises(DuplicateThreatError) as caught:
            repo.add({**DOMAIN, "description": "again"})
        assert caught.value.existing_id == first["threat_id"]
        assert len(repo.get_all()) == 1

    def test_add_batch_inserts_new_and_reports_duplicates(self, db_path):
        repo = ThreatRepository(db_path)
        repo.create_table()
        repo.add({**DOMAIN})
        other = {**DOMAIN, "threat_value": "second.example"}
        created, duplicates = repo.add_batch([{**DOMAIN}, other, {**other}])
        assert [t["threat_value"] for t in created] == ["second.example"]
        assert len(duplicates) == 2
        assert repo.existing_keys([("Domain", "second.example"), ("Domain", "absent.example")]) == \
            {("Domain", "second.example")}


# ---------- feed normalization (pure business rules) ----------

class TestFeedNormalization:
    @pytest.mark.parametrize("confidence, expected", [
        (0, "Low"), (39, "Low"), (40, "Medium"), (69.9, "Medium"), (70, "High"), (89, "High"), (90, "Critical"),
        (100, "Critical")])
    def test_confidence_boundaries(self, confidence, expected):
        assert severity_for({"confidence": confidence}) == expected

    @pytest.mark.parametrize("entry", [{"confidence": -1}, {"confidence": 101}, {"confidence": True},
                                       {"confidence": "90"}, {}])
    def test_invalid_confidence_raises(self, entry):
        with pytest.raises(ValueError):
            severity_for(entry)

    def test_explicit_severity_wins_over_confidence(self):
        assert severity_for({"severity": "critical", "confidence": 1}) == "Critical"

    def test_fixture_is_normalized_attributed_and_filtered(self):
        with open("scripts/omar/feed_fixture.json", encoding="utf-8") as handle:
            result = normalize_feed(json.load(handle))
        accepted = {(t["threat_type"], t["threat_value"]): t for t in result["accepted"]}
        assert len(accepted) == 8
        assert ("IP Address", "2001:db8::10") in accepted                 # IPv6 compressed and lower-cased
        assert ("Domain", "login-portal-update.example") in accepted      # domain lower-cased
        assert ("File Hash", "d41d8cd98f00b204e9800998ecf8427e") in accepted
        assert all(t["source"] == "Feed: Omar Mock Threat Feed" for t in accepted.values())
        assert accepted[("IP Address", "192.0.2.10")]["description"].startswith("[Omar Mock Threat Feed #MTF-001]")
        assert "<b>" not in accepted[("File Hash", "a3f1c2d4e5b6a7980a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f6071")][
            "description"]
        assert len(result["duplicates"]) == 1 and result["duplicates"][0]["index"] == 7
        reasons = " | ".join(r["reason"] for r in result["rejected"])
        assert len(result["rejected"]) == 5
        for expected in ("not a valid IPv4", "unsupported indicator type 'email'", "value must be a string",
                         "confidence between 0 and 100", "entry is not an object"):
            assert expected in reasons

    def test_existing_keys_are_reported_as_duplicates(self):
        document = {"feed": "f", "indicators": [{"type": "domain", "value": "a.example", "confidence": 50}]}
        result = normalize_feed(document, existing_keys={("Domain", "a.example")})
        assert result["accepted"] == [] and len(result["duplicates"]) == 1

    def test_feed_is_truncated_at_the_limit(self):
        document = {"feed": "big", "indicators": [
            {"type": "ipv4", "value": f"10.0.{i // 256}.{i % 256}", "confidence": 50} for i in range(MAX_INDICATORS + 5)]}
        result = normalize_feed(document)
        assert len(result["accepted"]) == MAX_INDICATORS
        assert "truncated" in result["rejected"][-1]["reason"]

    @pytest.mark.parametrize("document", [[], {"indicators": "x"}, {"feed": "no list"}, None])
    def test_wrong_document_shape_raises(self, document):
        with pytest.raises(FeedFormatError):
            normalize_feed(document)

    def test_clean_text_strips_markup_control_characters_and_bounds_length(self):
        assert clean_text("a<script>x</script>\x07b\n c", 100) == "ax b c"
        assert len(clean_text("y" * 50, 10)) == 10


# ---------- feed client against a real HTTP mock ----------

class TestFeedClient:
    def test_fetch_returns_the_document(self, feed):
        assert len(ThreatFeedClient(feed.feed_url).fetch()["indicators"]) == 14

    def test_slow_feed_times_out_within_the_bound(self, feed):
        feed.set_mode("slow")
        started = time.perf_counter()
        with pytest.raises(FeedUnavailableError, match="within 0.5 seconds"):
            ThreatFeedClient(feed.feed_url, timeout=0.5).fetch()
        assert time.perf_counter() - started < 2.5

    @pytest.mark.parametrize("mode, message", [("broken", "invalid JSON"), ("error", "HTTP 500"),
                                               ("html", "did not return JSON")])
    def test_bad_answers_raise_format_error(self, feed, mode, message):
        feed.set_mode(mode)
        with pytest.raises(FeedFormatError, match=message):
            ThreatFeedClient(feed.feed_url).fetch()

    @pytest.mark.parametrize("url", ["", "ftp://feed.example/x.json", "file:///etc/passwd"])
    def test_missing_or_unsafe_url_is_refused(self, url):
        with pytest.raises(FeedUnavailableError):
            ThreatFeedClient(url).fetch()

    def test_unreachable_feed(self, unused_url):
        # Linux refuses the connection at once; Windows retries until the connect timeout
        with pytest.raises(FeedUnavailableError, match="not reachable|did not answer"):
            ThreatFeedClient(unused_url + "/feed.json", timeout=1).fetch()


# ---------- feed endpoints ----------

class TestFeedEndpoints:
    def test_preview_stores_nothing(self, make_client, feed, auth):
        client = make_client(THREAT_FEED_URL=feed.feed_url)
        response = client.get("/threats/feed/preview", headers=auth(ANALYST))
        assert response.status_code == 200
        assert response.json["summary"] == {"feed": "Omar Mock Threat Feed", "accepted": 8, "rejected": 5,
                                            "duplicates": 1}
        assert client.get("/threats", headers=auth(ADMIN)).json["count"] == 0

    def test_import_then_reimport_is_idempotent(self, make_client, feed, auth, audit):
        client = make_client(THREAT_FEED_URL=feed.feed_url)
        client.post("/threats", json={"threat_type": "IP Address", "threat_value": "192.0.2.10",
                                      "description": "Known", "severity": "High", "source": "Manual"},
                    headers=auth(ADMIN))
        first = client.post("/threats/feed/import", headers=auth(ADMIN))
        assert first.status_code == 201
        assert first.json["summary"]["imported"] == 7
        assert first.json["summary"]["duplicates"] == 2          # in-feed duplicate + already stored
        assert audit.actions()[-1] == "THREAT_FEED_IMPORTED"
        second = client.post("/threats/feed/import", headers=auth(ADMIN))
        assert second.status_code == 200 and second.json["summary"]["imported"] == 0
        assert client.get("/threats", headers=auth(ADMIN)).json["count"] == 8

    @pytest.mark.parametrize("role", [ANALYST, AUDITOR, USER])
    def test_import_is_admin_only(self, make_client, feed, auth, role):
        client = make_client(THREAT_FEED_URL=feed.feed_url)
        assert client.post("/threats/feed/import", headers=auth(role)).status_code == 403

    def test_feed_down_gives_503_with_retry_after(self, make_client, unused_url, auth):
        client = make_client(THREAT_FEED_URL=unused_url + "/feed.json", THREAT_FEED_TIMEOUT=1)
        response = client.post("/threats/feed/import", headers=auth(ADMIN))
        assert response.status_code == 503
        assert response.headers["Retry-After"] == "30"

    def test_broken_feed_gives_502(self, make_client, feed, auth):
        feed.set_mode("broken")
        response = make_client(THREAT_FEED_URL=feed.feed_url).get("/threats/feed/preview", headers=auth(ADMIN))
        assert response.status_code == 502
        assert "invalid JSON" in response.json["message"]

    def test_feed_not_configured_gives_503(self, client, auth):
        assert client.get("/threats/feed/preview", headers=auth(ADMIN)).status_code == 503


# ---------- HTTP status codes 400 / 401 / 403 / 404 / 500 / 503 ----------

class TestStatusCodes:
    def test_400_boundary_on_description_length(self, client, auth):
        ok = client.post("/threats", json={**DOMAIN, "description": "d" * 1000}, headers=auth(ADMIN))
        too_long = client.post("/threats", json={**DOMAIN, "threat_value": "b.example", "description": "d" * 1001},
                               headers=auth(ADMIN))
        assert ok.status_code == 201
        assert too_long.status_code == 400 and "description" in too_long.json["errors"]

    def test_401_versus_403(self, client, auth):
        unauthenticated = client.get("/threats")
        forbidden = client.post("/threats", json=DOMAIN, headers=auth(USER))
        assert unauthenticated.status_code == 401 and "Missing authentication token" in unauthenticated.json["message"]
        assert forbidden.status_code == 403

    def test_404_missing_threat(self, client, auth):
        response = client.get("/threats/424242", headers=auth(ADMIN))
        assert response.status_code == 404 and response.json["message"] == "Threat with ID 424242 not found"

    def test_500_hides_internal_details(self, client, auth, monkeypatch):
        def explode():
            raise RuntimeError(r"secret detail C:\internal\path password=hunter2")
        monkeypatch.setattr(client.application.extensions["threat_repository"], "get_all", explode)
        response = client.get("/threats", headers=auth(ADMIN))
        assert response.status_code == 500
        assert response.json["message"] == "Internal server error"
        assert len(response.json["errors"]["reference"]) == 12
        assert "hunter2" not in response.get_data(as_text=True)

    def test_500_on_schema_fault(self, client, auth, db_path):
        with sqlite3.connect(db_path) as conn:
            conn.execute("ALTER TABLE threats RENAME TO threats_moved")
        response = client.get("/threats", headers=auth(ADMIN))
        assert response.status_code == 500
        assert "threats_moved" not in response.get_data(as_text=True)

    def test_503_when_database_is_locked(self, client, locked_database, auth):
        response = client.get("/threats", headers=auth(ADMIN))
        assert response.status_code == 503
        assert response.headers["Retry-After"] == "5"
        assert "temporarily unavailable" in response.json["message"]
