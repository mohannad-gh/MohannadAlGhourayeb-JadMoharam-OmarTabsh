# Database fault fixture for the Sprint II 500/503 demonstrations - DISPOSABLE FAULT INSTANCES ONLY
# Omar Tabsh - 202400798
#
# Runs in its own container against the volume of a fault instance (compose.omar-faults.yaml).
# The services contain no test-only trigger: the faults are created from outside, as a real
# operator problem would be.
#
#   lock  <db> <seconds>           hold an exclusive lock  -> the service answers 503 (database locked)
#   break <db> <table>             rename the table away   -> the service answers 500 (generic message)
#   repair <db> <table>            rename it back

import sqlite3
import sys
import time


def lock(db, seconds):
    conn = sqlite3.connect(db, isolation_level=None)
    conn.execute("BEGIN EXCLUSIVE")
    print(f"Exclusive lock held on {db} for {seconds} s", flush=True)
    time.sleep(float(seconds))
    conn.execute("ROLLBACK")
    print("Lock released", flush=True)


def break_table(db, table):
    with sqlite3.connect(db) as conn:
        conn.execute(f'ALTER TABLE "{table}" RENAME TO "{table}_fault_fixture"')
    print(f"Renamed {table} -> {table}_fault_fixture in {db}", flush=True)


def repair_table(db, table):
    with sqlite3.connect(db) as conn:
        conn.execute(f'ALTER TABLE "{table}_fault_fixture" RENAME TO "{table}"')
    print(f"Restored {table} in {db}", flush=True)


if __name__ == "__main__":
    action, database, argument = sys.argv[1], sys.argv[2], sys.argv[3]
    {"lock": lock, "break": break_table, "repair": repair_table}[action](database, argument)
