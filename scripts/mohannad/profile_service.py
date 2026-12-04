"""Run once per service and revision. All fixtures live in a temporary directory."""
import argparse
import cProfile
import inspect
import os
import platform
import pstats
import secrets
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from flask_jwt_extended import create_access_token
from line_profiler import LineProfiler
from memory_profiler import memory_usage
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[2]
BASE = "43c03a234483658e6bdf757d1fbe47f8acb11060"
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("service", choices=("users", "assets", "vulnerabilities"))
    parser.add_argument("revision", choices=("before", "after"))
    args = parser.parse_args()
    name = args.service

    with tempfile.TemporaryDirectory() as work:
        directory = Path(work)
        for filename in ("app.py", "models.py"):
            source = Path("services", name, filename)
            if args.revision == "before":
                contents = subprocess.check_output(["git", "show", f"{BASE}:{source}"], cwd=ROOT)
                (directory / filename).write_bytes(contents)
            else:
                shutil.copy(ROOT / source, directory / filename)
        os.environ.update(JWT_SECRET_KEY=secrets.token_hex(32), DATABASE_URL="sqlite:///" + str(directory/"demo.db"))
        sys.path.insert(0, work)
        import app as service
        with service.app.app_context():
            db = service.db
            if name == "users":
                db.session.add(service.User(full_name="Demo", username="demo", email="demo@example.test",
                    password_hash="unused", department="Lab", role="Regular User"))
                route, view = "/users/demo", service.get_user_by_username
            elif name == "assets":
                db.session.execute(service.Asset.__table__.insert(), [
                    dict(asset_name=f"asset-{i}", asset_type="Host", department="Lab", owner_id=i+1, criticality="High")
                    for i in range(10000)])
                route, view = "/assets/search?owner_id=9900", service.search_assets
            else:
                db.session.execute(service.Vulnerability.__table__.insert(), [
                    dict(title="Fixture", description="Lab", asset_id=i+1, cve_id="CVE-2026-1234", severity="High")
                    for i in range(10000)])
                route, view = "/vulnerabilities/search?asset_id=9900&cve_id=CVE-2026-1234", service.search_vulnerabilities
            db.session.commit()
            if name != "users":
                where = "owner_id=9900" if name=="assets" else "asset_id=9900 AND cve_id='CVE-2026-1234'"
                print("SQLite plan:", db.session.execute(text(f"EXPLAIN QUERY PLAN SELECT * FROM {name} WHERE {where}")).all())
            token = create_access_token(identity="1", additional_claims={"role":"Security Administrator"})
        client = service.app.test_client()
        def workload():
            for _ in range(100):
                response = client.get(route, headers={"Authorization":"Bearer "+token})
                assert response.status_code == 200
        print(platform.platform(), platform.python_version(), name, args.revision, route, flush=True)
        workload()
        samples = []
        for _ in range(5):
            start = time.perf_counter()
            workload()
            samples.append(round((time.perf_counter()-start)*1000, 2))
        print("Five batches of 100 requests (ms):", samples, "median:", statistics.median(samples))
        cpu = cProfile.Profile()
        cpu.runcall(workload)
        pstats.Stats(cpu).strip_dirs().sort_stats("cumulative").print_stats(12)
        lines = LineProfiler(inspect.unwrap(view))
        lines.runcall(workload)
        lines.print_stats()
        memory = memory_usage((workload,), interval=0.01, max_iterations=1)
        print("RSS MiB: start %.2f peak %.2f delta %.2f" % (memory[0],max(memory),max(memory)-memory[0]))


if __name__ == "__main__":
    main()
