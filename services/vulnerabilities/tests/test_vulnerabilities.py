import pytest


def test_access_control(api):
    module, client, headers = api
    assert client.get("/vulnerabilities").status_code == 401
    assert client.get("/vulnerabilities", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.get("/vulnerabilities", headers=headers("Regular User")).status_code == 403
    assert client.get("/vulnerabilities", headers=headers()).status_code == 200
    assert client.get("/vulnerabilities/9999", headers=headers()).status_code == 404


@pytest.mark.parametrize("statement, status", [("schema", 500), ("lock", 503)])
def test_database_failures(api, statement, status):
    import sqlite3
    module, client, headers = api
    engine = module.db.engine
    if statement == "schema":
        with engine.begin() as connection:
            connection.exec_driver_sql("ALTER TABLE vulnerabilities RENAME TO offline_fixture")
        response = client.get("/vulnerabilities", headers=headers())
    else:
        lock = sqlite3.connect(engine.url.database)
        try:
            lock.execute("BEGIN EXCLUSIVE")
            response = client.get("/vulnerabilities", headers=headers())
        finally:
            lock.close()
    assert response.status_code == status
    assert "sqlite" not in response.json["message"].lower()


def test_cve_scope_and_score(api):
    module, client, headers = api
    data = dict(title="Fixture", description="Example record", cve_id="CVE-2026-1234", asset_id=1, severity="High", cvss_score=10)
    assert client.post("/vulnerabilities", json={**data,"cvss_score":10.1}, headers=headers()).status_code == 400
    assert client.post("/vulnerabilities", json=data, headers=headers()).status_code == 201
    assert client.post("/vulnerabilities", json=data, headers=headers()).status_code == 409
    assert client.post("/vulnerabilities", json={**data,"asset_id":2}, headers=headers()).status_code == 201
    assert client.delete("/vulnerabilities/1", headers=headers()).status_code == 200
