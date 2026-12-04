from tests.test_jad_services import jad
import pytest
from common.jad_support import ApiError
from services.playbooks.routes import assignee


def test_playbooks_unqualified_assignee(app_factory):
    with app_factory("playbooks").app_context():
        with pytest.raises(ApiError, match="administrator or analyst"):
            assignee(3)


def test_playbooks_recommendation_and_scope(jad):
    apps, _, _, headers = jad
    client = apps["p"].test_client()
    path = "/playbooks/recommendations/1"
    result = client.get(path, headers=headers("analyst"))
    assert result.json["data"] == [{"playbook_id": 1, "name": "Phishing response"}]
    assert client.get(path, headers=headers("analyst", 5)).status_code == 403
    assert client.get("/playbooks/recommendations/999", headers=headers("admin")).status_code == 404
    with apps["p"].extensions["jad_repository"].connect(write=True) as conn:
        conn.execute("UPDATE incidents SET severity='Low' WHERE incident_id=1")
    assert client.get(path, headers=headers("admin")).json["data"] == []


def test_playbooks_batched_history(jad):
    apps, _, _, headers = jad
    client = apps["p"].test_client()
    assert client.post("/playbooks/1/actions", json={"description":"Next", "step_number":2},
                       headers=headers("admin")).status_code == 201
    data = client.get("/playbooks/1", headers=headers("auditor")).json["data"]
    first, second = data["actions"]
    assert first["history"] == []
    assert [row["action_id"] for row in second["history"]] == [second["action_id"]]
    assert data["progress"] == {"total":2, "completed":0}
