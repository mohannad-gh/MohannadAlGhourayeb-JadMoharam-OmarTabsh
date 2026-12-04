# Micro-benchmark used to choose the Threat Intelligence optimization (Sprint II requirement 4)
# Omar Tabsh - 202400798
#
#   python scripts/omar/sqlite_commit_experiment.py
#
# Compares the cost of one duplicate-check + insert with: three connections (the Sprint I pattern),
# one connection, and one connection with WAL journaling + synchronous=NORMAL.

import os
import sqlite3
import tempfile
import time

INSERTS = 200
folder = tempfile.mkdtemp(prefix="omar-sqlite-experiment-")


def fresh(name, wal=False):
    path = os.path.join(folder, f"{name}.db")
    conn = sqlite3.connect(path)
    if wal:
        conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, a TEXT UNIQUE, b TEXT)")
    conn.commit()
    conn.close()
    return path


def three_connections(path, i):
    for step in range(3):
        conn = sqlite3.connect(path)
        if step == 1:
            conn.execute("INSERT INTO t (a, b) VALUES (?, ?)", (f"v{i}", "x"))
        else:
            conn.execute("SELECT * FROM t WHERE a = ?", (f"v{i}",)).fetchone()
        conn.commit()
        conn.close()


def one_connection(path, i, pragmas=()):
    conn = sqlite3.connect(path)
    for pragma in pragmas:
        conn.execute(pragma)
    conn.execute("SELECT * FROM t WHERE a = ?", (f"v{i}",)).fetchone()
    conn.execute("INSERT INTO t (a, b) VALUES (?, ?)", (f"v{i}", "x"))
    conn.commit()
    conn.close()


CASES = [
    ("3 connections per insert (Sprint I)", fresh("three"), three_connections),
    ("1 connection per insert (Sprint II)", fresh("one"), one_connection),
    ("1 connection + WAL, synchronous=NORMAL", fresh("wal", wal=True),
     lambda path, i: one_connection(path, i, ("PRAGMA synchronous=NORMAL",))),
]

print(f"Omar Tabsh - SQLite commit experiment: {INSERTS} duplicate-check + insert operations per case")
for label, path, operation in CASES:
    started = time.perf_counter()
    for i in range(INSERTS):
        operation(path, i)
    print(f"{label:42s} {1000 * (time.perf_counter() - started) / INSERTS:7.2f} ms per insert")
