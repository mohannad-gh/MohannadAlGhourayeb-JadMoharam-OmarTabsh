"""Run the committed Postman collection against Compose and isolated failure fixtures.

Provide the same JWT_SECRET_KEY as the Compose deployment. Local fixture listeners
bind to random loopback ports. Only safe request fields and response JSON are exported.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import uuid
from contextlib import ExitStack
from importlib import import_module
from pathlib import Path

from werkzeug.serving import make_server
from common.auth import create_token
from scripts.seed_jad_demo import seed_demo

ROOT = Path(__file__).resolve().parents[1]


def run(destination, html_report=None):
    if not os.getenv("JWT_SECRET_KEY"):
        raise RuntimeError("Set JWT_SECRET_KEY to match the local Compose deployment")
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder, ExitStack() as stack:
        tmp = Path(folder)
        values = {role: create_token(i, role + "_dev", role, expires_minutes=10)
                  for i, role in [(1, "admin"), (3, "user"), (4, "auditor")]}
        values["run_id"] = uuid.uuid4().hex[:10]
        for service, port in [("incidents", 5003), ("notifications", 5008), ("playbooks", 5009)]:
            port = int(os.getenv(service.upper() + "_PORT", port))
            values[service] = f"http://127.0.0.1:{port}"
            for code in [500, 503]:
                path = str(tmp / f"{service}-{code}.sqlite")
                seed_demo(path)
                app = import_module(f"services.{service}.app").create_app(
                    {"DATABASE_PATH": path, "AUDIT_HOOK": lambda **event: True})
                # Damaged service schema -> genuine unexpected error. Missing identity
                # dependency -> temporary unavailability. Both DBs exist only for this run.
                table = service if code == 500 else "users"
                with app.extensions["jad_repository"].connect(write=True) as conn:
                    conn.execute(f"ALTER TABLE {table} RENAME TO offline_fixture")
                server = make_server("127.0.0.1", 0, app)
                threading.Thread(target=server.serve_forever, daemon=True).start()
                stack.callback(server.server_close)
                stack.callback(server.shutdown)
                values[service + str(code)] = f"http://127.0.0.1:{server.server_port}"
        env_path = tmp / "local.postman_environment.json"
        env_path.write_text(json.dumps({"name": "Local Sprint II", "values": [
            {"key": k, "value": v, "enabled": True} for k, v in values.items()]}))
        report = tmp / "run.json"
        cli = shutil.which("postman")
        if not cli:
            raise RuntimeError("Install the Postman CLI and add it to PATH")
        reporters = "cli,json,html" if html_report else "cli,json"
        command = [cli, "collection", "run", str(ROOT / "postman/Jad-Sprint-II.postman_collection.json"),
                   "-e", str(env_path), "--no-report-events", "-r", reporters,
                   "--reporter-json-export", str(report)]
        if html_report:
            command.extend(["--reporter-html-export", str(html_report)])
        result = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace")
        text = result.stdout + result.stderr
        for role in ["admin", "auditor", "user"]:
            text = text.replace(values[role], "[omitted]")
        (destination / "postman-cli.txt").write_text(text, encoding="utf-8")
        if not report.exists():
            raise RuntimeError("Postman produced no JSON report. See postman-cli.txt")
        data = json.loads(report.read_text(encoding="utf-8-sig"))["run"]
        collection = json.loads((ROOT / "postman/Jad-Sprint-II.postman_collection.json").read_text())
        names = [request["name"] for group in collection["item"] for request in group["item"]]
        # The CLI prints the resolved wire URL on its status line, including cursors.
        wire = re.findall(r"^\s+(GET|POST) (http://\S+) \[(\d{3}) ", text, flags=re.M)
        calls = []
        for name, execution, (method, url, code) in zip(names, data["executions"], wire, strict=True):
            response = execution["response"]
            stream = response["stream"]
            raw = stream["data"] if isinstance(stream, dict) else stream
            assert int(code) == response["code"]
            request = execution.get("requestExecuted", {})
            request_body = request.get("body") or request.get("request", {}).get("body") or {}
            calls.append(dict(case=name, method=method, url=url, code=int(code),
                              input=request_body.get("raw") if isinstance(request_body, dict) else request_body,
                              body=json.loads(bytes(raw).decode()) if raw else None))
        stats = {label: {"executed": int(count), "failed": int(failed)}
                 for label, count, failed in re.findall(r"\|\s*(requests|assertions)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|", text)}
        (destination / "postman-http.json").write_text(json.dumps({"stats": stats, "calls": calls}, indent=2))
        if result.returncode or data.get("failures"):
            raise RuntimeError("Postman assertions failed. See the execution records.")
        print(f"Postman verified {len(calls)} HTTP exchanges.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT/"docs/jad/evidence")
    parser.add_argument("--html-report", type=Path, help="Private local Postman HTML report. May contain temporary authorization headers.")
    args = parser.parse_args()
    run(args.output, args.html_report)

