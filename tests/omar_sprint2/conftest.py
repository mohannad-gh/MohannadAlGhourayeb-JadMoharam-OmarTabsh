# Sprint II fixtures for Omar Tabsh's services (Threat Intelligence, Audit Logging, Security Reports)
# Omar Tabsh - 202400798
#
# Everything runs against temporary SQLite files (pytest tmp_path) and local servers on free
# ports, so no test touches a demonstration or production database.
# Fixtures from tests/conftest.py (db_path, audit, tokens, auth) are reused.

import sqlite3
import threading

import pytest
from werkzeug.serving import make_server

from common import database


class LiveServer:
    """Run a WSGI app on 127.0.0.1 on a free port in a background thread."""

    def __init__(self, app):
        self.server = make_server("127.0.0.1", 0, app, threaded=True)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def live_server():
    servers = []

    def start(app):
        server = LiveServer(app)
        servers.append(server)
        return server

    yield start
    for server in servers:
        server.stop()


@pytest.fixture
def unused_url():
    """A URL on which nothing listens (the port is reserved, then released)."""
    probe = make_server("127.0.0.1", 0, lambda environ, start_response: [])
    port = probe.server_port
    probe.server_close()
    return f"http://127.0.0.1:{port}"


@pytest.fixture
def short_busy_timeout(monkeypatch):
    """Make 'database is locked' appear after 0.2 s instead of 5 s."""
    monkeypatch.setattr(database, "BUSY_TIMEOUT_SECONDS", 0.2)


@pytest.fixture
def locked_database(db_path, short_busy_timeout):
    """Fault fixture: another connection holds an exclusive lock on the test database."""
    holder = sqlite3.connect(db_path, isolation_level=None)
    holder.execute("BEGIN EXCLUSIVE")
    yield db_path
    holder.execute("ROLLBACK")
    holder.close()
