import pytest


def test_access_control(api):
    module, client, headers = api
    assert client.get("/users").status_code == 401
    assert client.get("/users", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.get("/users", headers=headers("Regular User")).status_code == 403
    assert client.get("/users", headers=headers()).status_code == 200
    assert client.get("/users/9999", headers=headers()).status_code == 404


@pytest.mark.parametrize("statement, status", [("schema", 500), ("lock", 503)])
def test_database_failures(api, statement, status):
    import sqlite3
    module, client, headers = api
    engine = module.db.engine
    if statement == "schema":
        with engine.begin() as connection:
            connection.exec_driver_sql("ALTER TABLE users RENAME TO offline_fixture")
        response = client.get("/users", headers=headers())
    else:
        lock = sqlite3.connect(engine.url.database)
        try:
            lock.execute("BEGIN EXCLUSIVE")
            response = client.get("/users", headers=headers())
        finally:
            lock.close()
    assert response.status_code == status
    assert "sqlite" not in response.json["message"].lower()


def test_login_limit_and_success(api):
    module, client, headers = api
    assert client.post("/users/login", json={}).status_code == 400
    assert client.post("/users/login", json={"username":"user2","password":"bad"}).status_code == 401
    assert client.post("/users/login", json={"username":"user2","password":"demo-pass"}).status_code == 200
    assert client.post("/users/login", json={}).status_code == 429


def test_registration_and_self_access(api):
    module, client, headers = api
    data = dict(username="new", email="new@example.test", full_name="Example", department="Lab", password="12345678")
    assert client.post("/users/register", json=data).status_code == 201
    assert client.post("/users/register", json=data).status_code == 409
    result = client.get("/users/user2", headers=headers("Regular User"))
    assert result.status_code == 200
    assert "password_hash" not in result.json["user"]
