import pytest
from common.jad_support import ApiError, personal_access
from flask import g

from tests.test_jad_services import jad


def test_notifications_ownership_guard(app_factory):
    with app_factory("notifications").test_request_context():
        g.current_user = {"user_id": 3, "role": "user"}
        with pytest.raises(ApiError, match="own notifications") as rejected:
            personal_access({"user_id": 6})
        assert rejected.value.status == 403


def test_notifications_pages_and_ownership(jad):
    apps, _, _, headers = jad
    client = apps["n"].test_client()
    payload = dict(user_id=3, title="Second", message="Alert", type="Security Alert", severity="High")
    assert client.post("/notifications", json=payload, headers=headers("admin")).status_code == 201
    path = "/v2/notifications/user/3"
    first = client.get(path + "?limit=1", headers=headers("user")).json
    second = client.get(path + f"?limit=1&before={first['next_before']}", headers=headers("user")).json
    original = client.get("/notifications/user/3", headers=headers("user")).json
    assert original["data"] == first["data"] + second["data"]
    assert second["next_before"] is None
    assert client.get(path, headers=headers("analyst")).status_code == 403


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "before=-1", "limit=1&limit=2", "page=2", "before=9223372036854775808"])
def test_notifications_invalid_cursor(query, jad):
    apps, _, _, headers = jad
    response = apps["n"].test_client().get("/v2/notifications/user/3?" + query, headers=headers("user"))
    assert response.status_code == 400
