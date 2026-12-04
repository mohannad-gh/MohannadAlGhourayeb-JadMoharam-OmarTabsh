"""Compare the same authenticated Flask route on a specified source checkout."""
import argparse
import cProfile
import hashlib
import importlib
import json
import os
import platform
import pstats
import statistics
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

from line_profiler import LineProfiler
from memory_profiler import memory_usage


def populate(conn, service):
    if service == "incidents":
        conn.executemany("INSERT INTO incidents(title,description,category,severity,reporter_id,asset_id,created_at) "
                         "VALUES(?,'sample','Phishing','High',3,1,'2026-01-01')",
                         ((f"Incident {i}",) for i in range(5000)))
        return "/incidents", "all_incidents", "5000 incidents returned per request"
    if service == "notifications":
        conn.executemany("INSERT INTO notifications(user_id,title,message,type,severity,created_at) "
                         "VALUES(3,'Alert','sample','Security Alert',?,'2026-01-01')",
                         (("Critical" if i % 2000 == 0 else "Low",) for i in range(80000)))
        return "/notifications/search?severity=Critical", "search", "40 matching alerts from 80000"
    conn.execute("INSERT INTO playbooks VALUES(1,'Response','sample','Phishing','High',1,'2026-01-01')")
    for step in range(1, 101):
        conn.execute("INSERT INTO response_actions(playbook_id,description,step_number) VALUES(1,'Inspect',?)", (step,))
        conn.execute("INSERT INTO action_history(action_id,playbook_id,actor_id,event,description,step_number,changed_at)"
                     " VALUES(?,1,1,'created','Inspect',?,'2026-01-01')", (step, step))
    return "/playbooks/1", "detail", "100 actions with one history event each"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("service", choices=["incidents", "notifications", "playbooks"])
    parser.add_argument("--source", type=Path, default=Path.cwd())
    args = parser.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    from common.auth import create_token
    from common.jad_support import JadRepository
    from scripts.seed_jad_demo import seed_demo
    module = importlib.import_module(f"services.{args.service}.app")
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "profile.sqlite")
        seed_demo(path)
        app = module.create_app({"DATABASE_PATH": path, "AUDIT_HOOK": lambda **event: True})
        repository = app.extensions["jad_repository"]
        with repository.connect() as conn:
            url, function, size = populate(conn, args.service)
            if args.service == "notifications":
                print("QUERY PLAN:", conn.execute("EXPLAIN QUERY PLAN SELECT * FROM notifications WHERE "
                      "severity='Critical' ORDER BY notification_id DESC").fetchone()["detail"])
        client = app.test_client()
        headers = {"Authorization": "Bearer " + create_token(1, "admin_dev", "admin")}
        def batch(n=5):
            for _ in range(n):
                result = client.get(url, headers=headers)
                assert result.status_code == 200
            return hashlib.sha256(result.data).hexdigest()
        digest = batch(2)
        print(platform.platform(), platform.python_version(), "SQLite", __import__("sqlite3").sqlite_version)
        print("GET", url, "|", size, "| 5 batches x 5 requests, after 2 warmups")
        walls, cpus = [], []
        for _ in range(5):
            wall, cpu = time.perf_counter(), time.process_time()
            assert batch() == digest
            walls.append((time.perf_counter() - wall) * 200)
            cpus.append((time.process_time() - cpu) * 200)
        profiler = cProfile.Profile()
        profiler.runcall(batch)
        pstats.Stats(profiler).strip_dirs().sort_stats("cumulative").print_stats(12)
        lines = LineProfiler()
        import inspect
        route = inspect.unwrap(getattr(importlib.import_module(f"services.{args.service}.routes"), function))
        lines.add_function(route)
        lines.add_function(JadRepository.all)
        lines.runcall(batch, 3)
        lines.print_stats(output_unit=1e-3)
        tracemalloc.start()
        batch(1)
        peak = tracemalloc.get_traced_memory()[1] / 1048576
        tracemalloc.stop()
        samples = memory_usage((batch, (5,)), interval=0.01, max_iterations=1)
        print("METRICS", json.dumps(dict(wall_ms=round(statistics.median(walls), 3),
              cpu_ms=round(statistics.median(cpus), 3), python_peak_mib=round(peak, 3),
              rss_peak_mib=round(max(samples), 3), sha256=digest, samples_ms=[round(x,3) for x in walls])))


if __name__ == "__main__":
    main()
