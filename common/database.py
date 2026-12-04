# Small helper for opening the shared SQLite database
# Omar Tabsh - 202400798

import os
import sqlite3
from contextlib import contextmanager

# Seconds to wait for a lock held by another connection before SQLite reports "database is locked"
BUSY_TIMEOUT_SECONDS = float(os.environ.get("SQLITE_BUSY_TIMEOUT", "5"))


@contextmanager
def connect(db_path):
    """Open a connection, commit if the block succeeds, roll back if it fails, always close."""
    folder = os.path.dirname(db_path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=BUSY_TIMEOUT_SECONDS)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
