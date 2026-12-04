import pytest


def test_access_control(api):
    module, client, headers = api
    assert client.get("/assets").status_code == 401
    assert client.get("/assets", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.get("/assets", headers=headers("Regular User")).status_code == 403
    assert client.get("/assets", headers=headers()).status_code == 200
    assert client.get("/assets/9999", headers=headers()).status_code == 404


@pytest.mark.parametrize("statement, status", [("schema", 500), ("lock", 503)])
def test_database_failures(api, statement, status):
    import sqlite3
    module, client, headers = api
    engine = module.db.engine
    if statement == "schema":
        with engine.begin() as connection:
            connection.exec_driver_sql("ALTER TABLE assets RENAME TO offline_fixture")
        response = client.get("/assets", headers=headers())
    else:
        lock = sqlite3.connect(engine.url.database)
        try:
            lock.execute("BEGIN EXCLUSIVE")
            response = client.get("/assets", headers=headers())
        finally:
            lock.close()
    assert response.status_code == status
    assert "sqlite" not in response.json["message"].lower()


def test_asset_search_and_update(api):
    module, client, headers = api
    data = dict(asset_name="router", asset_type="network", department="lab", owner_id=1, criticality="High")
    assert client.post("/assets", json={**data, "owner_id":False}, headers=headers()).status_code == 400
    assert client.post("/assets", json=data, headers=headers()).status_code == 201
    assert client.post("/assets", json=data, headers=headers()).status_code == 409
    assert client.get("/assets/search?owner_id=1", headers=headers()).json["assets"][0]["asset_name"] == "router"
    assert client.get("/ready").status_code == 200
    assert client.put("/assets/1", json={"department":"IT"}, headers=headers()).status_code == 200
    assert client.delete("/assets/1", headers=headers()).status_code == 200
