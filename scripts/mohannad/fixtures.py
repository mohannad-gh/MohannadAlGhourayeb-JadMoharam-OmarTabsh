"""Import each standalone Flask app in its own test process."""
import importlib
import os
import secrets
import sys
from pathlib import Path

import pytest
from flask_jwt_extended import create_access_token


@pytest.fixture
def api(tmp_path, monkeypatch, request):
    service = Path(request.path).parents[1]
    monkeypatch.syspath_prepend(str(service))
    monkeypatch.setenv("DATABASE_URL", "sqlite:///" + str(tmp_path / "test.db"))
    monkeypatch.setenv("JWT_SECRET_KEY", secrets.token_hex(32))
    monkeypatch.setenv("LOGIN_RATE_LIMIT", "3 per minute")
    module = importlib.import_module("app")
    module.app.config.update(TESTING=True, PROPAGATE_EXCEPTIONS=False)
    with module.app.app_context():
        if service.name == "users":
            for i, role in enumerate(("Security Administrator", "Regular User"), 1):
                module.db.session.add(module.User(id=i, username=f"user{i}", full_name="Fixture",
                    department="Lab", email=f"{i}@example.test", role=role,
                    password_hash=module.bcrypt.generate_password_hash("demo-pass").decode()))
            module.db.session.commit()
        def headers(role="Security Administrator"):
            identity = "1" if role == "Security Administrator" else "2"
            token = create_access_token(identity=identity, additional_claims={"role": role})
            return {"Authorization": "Bearer " + token}
        yield module, module.app.test_client(), headers
        module.db.session.remove()
        module.db.engine.dispose()
    for key in ("app", "models"):
        sys.modules.pop(key, None)
