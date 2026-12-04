# Repeatable profiling workloads for Omar Tabsh's services (Sprint II requirement 4)
# Omar Tabsh - 202400798
#
#   python scripts/omar/profile_service.py threat_intelligence --source ../omar435-baseline --label before
#   python scripts/omar/profile_service.py threat_intelligence --source . --label after
#
# --source selects the code being measured: a checkout of the Sprint I baseline commit (ede132d) or
# the Sprint II working tree. The workload, inputs, repetitions and machine are identical, so the
# two runs are directly comparable. Every run uses fresh temporary SQLite databases.
#
# Measurements per run:
#   wall time     median of BATCHES timed batches after one warm-up batch (time.perf_counter)
#   CPU time      process CPU seconds for the same batches (time.process_time)
#   cProfile      one extra batch, top functions by cumulative time
#   line_profiler one extra batch, line timings of the optimized function(s)
#   memory        memory_profiler peak RSS during one batch + tracemalloc peak Python allocations
#   equivalence   SHA-256 of the normalized responses (time-dependent fields removed)

import argparse
import cProfile
import hashlib
import io
import json
import os
import pstats
import random
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

BATCHES = 5


def load_source(source):
    """Import the services from the selected source tree only."""
    root = str(Path(source).resolve())
    here = str(Path(__file__).resolve().parents[2])
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != Path(here)]
    sys.path.insert(0, root)
    os.environ.setdefault("JWT_SECRET_KEY", "profiling-only-secret-" + "x" * 32)
    os.environ.setdefault("SERVICE_API_KEY", "profiling-only-service-key")
    return root


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


# ------------------------------------------------------------------ Threat Intelligence
class ThreatWorkload:
    title = "POST /threats - create 500 indicators (fresh database per batch)"
    size = 500

    def __init__(self):
        from common.auth import create_token
        self.headers = {"Authorization": "Bearer " + create_token(1, "profiler", "admin")}
        rng = random.Random(435)
        types = ["Domain", "IP Address", "File Hash"]
        self.bodies = []
        for index in range(self.size):
            kind = types[index % 3]
            value = {"Domain": f"host-{index}.example", "IP Address": f"10.{index // 250}.{index % 250}.{rng.randint(1, 250)}",
                     "File Hash": hashlib.md5(f"sample-{index}".encode()).hexdigest()}[kind]
            self.bodies.append({"threat_type": kind, "threat_value": value, "description": f"Profiling indicator {index}",
                                "severity": ("Low", "Medium", "High", "Critical")[index % 4], "source": "Profiler"})
        self.tmp = tempfile.mkdtemp(prefix="omar-profile-threats-")
        self.count = 0

    def prepare(self):
        from services.threat_intelligence.app import create_app
        self.count += 1
        db = os.path.join(self.tmp, f"threats-{self.count}.sqlite")
        app = create_app({"DATABASE_PATH": db, "AUDIT_HOOK": lambda **event: True, "TESTING": True})
        return app.test_client()

    def run(self, client):
        responses = []
        for body in self.bodies:
            response = client.post("/threats", json=body, headers=self.headers)
            responses.append((response.status_code, response.get_json()))
        return responses

    def normalize(self, responses):
        return [(status, {k: v for k, v in body["data"].items() if k != "date_added"}) for status, body in responses]

    def line_targets(self):
        from services.threat_intelligence import repository, routes
        names = ["add", "_insert", "find_by_indicator", "get_by_id"]
        functions = [getattr(repository.ThreatRepository, n) for n in names if hasattr(repository.ThreatRepository, n)]
        return [routes.add_threat.__wrapped__, *functions]


# ------------------------------------------------------------------ Audit Logging
class AuditWorkload:
    title = "GET /logs/search?date=D - 120 date searches over 60,000 audit records"
    days = 120
    per_day = 500

    def __init__(self):
        from common.auth import create_token
        self.headers = {"Authorization": "Bearer " + create_token(4, "profiler", "auditor")}
        self.tmp = tempfile.mkdtemp(prefix="omar-profile-logs-")
        self.db = os.path.join(self.tmp, "logs.sqlite")
        from services.audit_logging.repository import AuditLogRepository
        AuditLogRepository(self.db).create_table()
        rng = random.Random(435)
        rows = []
        for day in range(self.days):
            date = time.strftime("%Y-%m-%d", time.gmtime(1756684800 + day * 86400))   # from 2025-09-01
            for n in range(self.per_day):
                stamp = f"{date} {n * 172 // 3600:02d}:{(n * 172 // 60) % 60:02d}:{n * 172 % 60:02d}"
                rows.append((rng.randint(1, 50), rng.choice(["LOGIN_SUCCESS", "LOGIN_FAILED", "THREAT_CREATED",
                                                             "UNAUTHORIZED_ACCESS"]),
                             f"Profiling event {day}-{n}", stamp, rng.choice(["Information", "Warning", "Critical"]),
                             "Users"))
        with sqlite3.connect(self.db) as conn:
            conn.executemany("INSERT INTO logs (user_id, action, description, timestamp, severity, related_service) "
                             "VALUES (?, ?, ?, ?, ?, ?)", rows)
        self.dates = sorted({row[3][:10] for row in rows})

    def prepare(self):
        from services.audit_logging.app import create_app
        return create_app({"DATABASE_PATH": self.db, "TESTING": True}).test_client()

    def run(self, client):
        return [(r.status_code, r.get_json()) for r in
                (client.get(f"/logs/search?date={date}", headers=self.headers) for date in self.dates)]

    def normalize(self, responses):
        return [(status, body["count"], [row["log_id"] for row in body["data"]]) for status, body in responses]

    def line_targets(self):
        from services.audit_logging import repository, routes
        return [routes.search_logs.__wrapped__, repository.AuditLogRepository.search]


# ------------------------------------------------------------------ Security Reports
UPSTREAM_CODE = r'''
import json, sqlite3, sys
from flask import Flask, Response
from waitress import serve
db, port = sys.argv[1], int(sys.argv[2])
app = Flask("upstream")
@app.get("/<path:_path>")
def records(_path):
    # Like a real service: read every row from SQLite and serialize it on each request
    with sqlite3.connect(db) as conn:
        conn.row_factory = sqlite3.Row
        rows = [dict(row) for row in conn.execute("SELECT * FROM records")]
    return Response(json.dumps({"status": "success", "count": len(rows), "data": rows}), content_type="application/json")
serve(app, host="127.0.0.1", port=port, threads=4, _quiet=True)
'''


class ReportsWorkload:
    title = "GET /reports/summary - 30 summaries, 4 upstream services (500 users, 1,000 assets, 2,000 incidents, 2,000 threats)"
    requests = 30

    def __init__(self):
        from common.auth import create_token
        self.headers = {"Authorization": "Bearer " + create_token(1, "profiler", "admin")}
        self.tmp = tempfile.mkdtemp(prefix="omar-profile-reports-")
        rng = random.Random(435)
        datasets = {
            "users": [{"id": i, "username": f"user{i}", "role": "user"} for i in range(500)],
            "assets": [{"id": i, "asset_name": f"asset-{i}", "asset_type": rng.choice(["Server", "Workstation", "Database"]),
                        "criticality": rng.choice(["Low", "Medium", "High", "Critical"])} for i in range(1000)],
            "incidents": [{"incident_id": i, "severity": rng.choice(["Low", "Medium", "High", "Critical"]),
                           "status": rng.choice(["Open", "Under Investigation", "Mitigated", "Resolved", "Closed"]),
                           "title": f"Incident {i}"} for i in range(2000)],
            "threats": [{"threat_id": i, "threat_type": "Domain", "threat_value": f"t{i}.example",
                         "severity": rng.choice(["Low", "Medium", "High", "Critical"]), "source": "Profiler",
                         "date_added": f"2026-11-{1 + i % 28:02d} 10:00:00"} for i in range(2000)],
        }
        self.processes, self.urls = [], {}
        for offset, (name, rows) in enumerate(datasets.items()):
            db = os.path.join(self.tmp, f"{name}.sqlite")
            columns = list(rows[0])
            with sqlite3.connect(db) as conn:
                conn.execute(f"CREATE TABLE records ({', '.join(columns)})")
                conn.executemany(f"INSERT INTO records VALUES ({', '.join('?' * len(columns))})",
                                 [tuple(row[c] for c in columns) for row in rows])
            port = 19400 + offset
            self.processes.append(subprocess.Popen([sys.executable, "-c", UPSTREAM_CODE, db, str(port)]))
            self.urls[name] = f"http://127.0.0.1:{port}"
        import requests
        for url in self.urls.values():
            for _ in range(100):
                try:
                    requests.get(url + "/ping", timeout=1)
                    break
                except requests.RequestException:
                    time.sleep(0.1)

    def prepare(self):
        from services.security_reports.app import create_app
        return create_app({"SERVICE_URLS": self.urls, "AUDIT_HOOK": lambda **event: True, "TESTING": True}).test_client()

    def run(self, client):
        return [(r.status_code, r.get_json()) for r in
                (client.get("/reports/summary", headers=self.headers) for _ in range(self.requests))]

    def normalize(self, responses):
        return [(status, {k: v for k, v in body["data"].items() if k != "generated_at"}) for status, body in responses]

    def line_targets(self):
        from services.security_reports import data_sources, routes
        return [routes._generate, data_sources.ServiceClient.fetch_all]

    def close(self):
        for process in self.processes:
            process.terminate()


WORKLOADS = {"threat_intelligence": ThreatWorkload, "audit_logging": AuditWorkload, "security_reports": ReportsWorkload}


SNAPSHOTS = os.environ.get("OMAR_SNAPSHOTS") == "1"


def section(name):
    """Under the evidence capture tool: screenshot the finished section, then clear the screen."""
    if SNAPSHOTS:
        print(f"[[snapshot:{name}]]", flush=True)
        print("[[clear]]", flush=True)


def measure(service, source, label, output):
    root = load_source(source)
    workload = WORKLOADS[service]()
    lines = []

    def say(text=""):
        print(text, flush=True)
        lines.append(text)

    commit = subprocess.run(["git", "-C", root, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    say(f"Omar Tabsh - Sprint II profiling - {service} - {label.upper()}")
    say(f"Source tree : {root} (commit {commit})")
    say(f"Workload    : {workload.title}")
    say(f"Python      : {sys.version.split()[0]} on {sys.platform}; {BATCHES} timed batches after 1 warm-up batch")

    workload.run(workload.prepare())                                     # warm-up
    walls, cpus, result = [], [], None
    for _ in range(BATCHES):
        client = workload.prepare()
        wall, cpu = time.perf_counter(), time.process_time()
        result = workload.run(client)
        walls.append(time.perf_counter() - wall)
        cpus.append(time.process_time() - cpu)
    fingerprint = digest(workload.normalize(result))
    statuses = sorted({status for status, _ in result})
    say(f"\nWall time per batch (s): {', '.join(f'{w:.3f}' for w in walls)}")
    say(f"Median wall time       : {statistics.median(walls):.3f} s   CPU median: {statistics.median(cpus):.3f} s")
    say(f"Responses              : {len(result)} (HTTP {statuses})   output SHA-256: {fingerprint[:16]}")
    section("timing")

    profiler = cProfile.Profile()
    client = workload.prepare()
    profiler.runcall(workload.run, client)
    stream = io.StringIO()
    stats = pstats.Stats(profiler, stream=stream).strip_dirs().sort_stats("cumulative")
    stats.print_stats(16)
    say("\n--- cProfile (one batch, top 16 by cumulative time) ---")
    say("\n".join(l for l in stream.getvalue().splitlines() if l.strip())[:6000])
    stream = io.StringIO()
    pstats.Stats(profiler, stream=stream).strip_dirs().sort_stats("tottime").print_stats(8)
    say("\n--- cProfile (top 8 by own time) ---")
    say("\n".join(l for l in stream.getvalue().splitlines() if l.strip() and ("ncalls" in l or ":" in l or "{" in l)))
    section("cprofile")

    from line_profiler import LineProfiler
    from line_profiler.line_profiler import show_func
    line_profiler = LineProfiler(*workload.line_targets())
    client = workload.prepare()
    line_profiler.runcall(workload.run, client)
    stats = line_profiler.get_stats()
    for (filename, lineno, func_name), timings in stats.timings.items():
        if not timings:
            continue
        stream = io.StringIO()
        show_func(filename, lineno, func_name, timings, stats.unit, output_unit=1e-3, stream=stream, stripzeros=True)
        say(f"\n--- line_profiler: {func_name} (one batch, times in ms) ---")
        say("\n".join(l for l in stream.getvalue().splitlines() if l.strip() and not l.startswith("Timer unit")))
        section(f"lines-{func_name.strip('_')}")

    from memory_profiler import memory_usage
    client = workload.prepare()
    baseline_mib = memory_usage(-1, interval=0.05, timeout=0.2, max_usage=True)
    peak_mib = memory_usage((workload.run, (client,), {}), interval=0.01, max_usage=True)
    client = workload.prepare()
    tracemalloc.start()
    workload.run(client)
    _, traced_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    say("\n--- memory ---")
    say(f"memory_profiler peak RSS during one batch: {peak_mib:.1f} MiB (process before batch: {baseline_mib:.1f} MiB)")
    say(f"tracemalloc peak Python allocations      : {traced_peak / 1048576:.2f} MiB")
    say(f"\nRESULT {label.upper()}: median {statistics.median(walls):.3f} s per batch, "
        f"peak RSS {peak_mib:.1f} MiB, output SHA-256 {fingerprint[:16]}")

    summary = {"service": service, "label": label, "commit": commit, "workload": workload.title, "batches": BATCHES,
               "wall_seconds": walls, "median_wall_seconds": statistics.median(walls),
               "median_cpu_seconds": statistics.median(cpus), "responses": len(result), "statuses": statuses,
               "output_sha256": fingerprint, "peak_rss_mib": peak_mib, "rss_before_mib": baseline_mib,
               "tracemalloc_peak_mib": traced_peak / 1048576}
    if output:
        Path(output).write_text(json.dumps(summary, indent=2))
        say(f"\nSummary written to {output}")
    if hasattr(workload, "close"):
        workload.close()
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("service", choices=sorted(WORKLOADS))
    parser.add_argument("--source", default=".")
    parser.add_argument("--label", required=True, choices=["before", "after"])
    parser.add_argument("--output")
    args = parser.parse_args()
    measure(args.service, args.source, args.label, args.output)
