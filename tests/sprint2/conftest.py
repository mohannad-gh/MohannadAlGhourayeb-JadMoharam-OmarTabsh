from importlib import import_module

import pytest

from scripts.seed_jad_demo import seed_demo


@pytest.fixture
def app_factory(tmp_path):
    database = str(tmp_path / "isolated.sqlite")
    seed_demo(database)

    def make(service):
        factory = import_module(f"services.{service}.app").create_app
        return factory({"DATABASE_PATH": database, "AUDIT_HOOK": lambda **event: True,
                        "NOTIFICATION_HOOK": lambda payload: True})
    return make
