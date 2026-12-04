import pytest

ENDPOINTS = {"incidents": "/incidents", "notifications": "/notifications", "playbooks": "/playbooks"}


@pytest.mark.parametrize("service", ENDPOINTS)
@pytest.mark.parametrize("expected", [400, 401, 403, 404, 500, 503])
def test_status_contract(service, expected, app_factory, auth, monkeypatch):
    app = app_factory(service)
    client = app.test_client()
    path = ENDPOINTS[service]
    headers = auth("admin")
    if expected == 400:
        response = client.post(path, json={}, headers=headers)
    elif expected == 401:
        response = client.get(path + "/999")
    elif expected == 403:
        response = client.post(path, json={}, headers=auth("auditor"))
    elif expected == 404:
        response = client.get(path + "/999", headers=headers)
    elif expected == 500:
        def fail(*args, **kwargs):
            raise RuntimeError("private internal diagnostic")
        monkeypatch.setattr(app.extensions["jad_repository"], "one", fail)
        response = client.get(path + "/999", headers=headers)
        assert "private" not in response.get_data(as_text=True)
    else:
        # A missing identity dependency in a disposable integration database.
        with app.extensions["jad_repository"].connect() as conn:
            conn.execute("ALTER TABLE users RENAME TO unavailable_users")
        response = client.get(path + "/999", headers=headers)
    assert response.status_code == expected
    assert response.json["status"] == "error"
    assert response.json["message"]
