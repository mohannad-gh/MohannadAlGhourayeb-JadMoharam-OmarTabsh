import pytest

from common.jad_support import ApiError, enum, SEVERITIES
from tests.test_jad_services import jad


def test_incidents_distribution(jad):
    apps, _, _, headers = jad
    client = apps['i'].test_client()
    payload = dict(title="Second", description="Test", category="Phishing", severity="High", asset_id=1)
    assert client.post("/incidents", json=payload, headers=headers("admin")).status_code == 201
    result = client.get("/incidents/analytics", headers=headers("auditor")).json
    assert result["count"] == 2
    assert result["data"] == [{"severity": "High", "status": "Open", "count": 2}]
    assert client.get("/incidents/analytics", headers=headers("analyst")).status_code == 403


def test_incidents_empty_distribution(app_factory, auth):
    response = app_factory("incidents").test_client().get("/incidents/analytics", headers=auth("admin"))
    assert response.json == {"status": "success", "data": [], "count": 0}


def test_incidents_unknown_severity():
    with pytest.raises(ApiError, match="severity must be one of"):
        enum("urgent", "severity", SEVERITIES)
