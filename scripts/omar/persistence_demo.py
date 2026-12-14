# Persistence demo: create a record, remove and recreate the container, retrieve the record
# Omar Tabsh - 202400798
#
#   python -m scripts.omar.persistence_demo
#
# Threat Intelligence keeps its SQLite database on the named volume "threat-data", not inside the
# container. Removing the container deletes the container's own filesystem, but the volume stays, so
# a brand-new container started from the same image still has the record.
# Tokens come from the local environment written by scripts.omar.postman_environment (never printed).

import json
import subprocess
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ["docker", "compose", "-f", str(ROOT / "compose.omar.yaml")]
SERVICE = "threat-intelligence"
URL = "http://127.0.0.1:15004"


def admin_headers():
    environment = json.loads((ROOT / "deploy" / "omar" / "secrets" / "postman-environment.json").read_text())
    token = next(v["value"] for v in environment["values"] if v["key"] == "admin_token")
    return {"Authorization": f"Bearer {token}"}


def container_id():
    result = subprocess.run(COMPOSE + ["ps", "-q", SERVICE], capture_output=True, text=True, cwd=ROOT)
    return result.stdout.strip()[:12] or "(none)"


def compose(*args):
    print(f"   > docker compose {' '.join(args)}", flush=True)
    subprocess.run(COMPOSE + list(args), cwd=ROOT, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def show(label, response):
    print(f"   HTTP {response.status_code}")
    record = response.json().get("data", {})
    for key in ("threat_id", "threat_type", "threat_value", "severity", "date_added"):
        print(f"   {key:<13} {record.get(key)}")


def main():
    headers = admin_headers()
    value = f"persistence-demo-{time.strftime('%H%M%S')}.example"

    print("1. Create a record")
    created = requests.post(f"{URL}/threats", headers=headers, timeout=10, json={
        "threat_type": "Domain", "threat_value": value, "severity": "High", "source": "Omar Tabsh demo",
        "description": "Created before the container was removed"})
    show("created", created)
    threat_id = created.json()["data"]["threat_id"]

    print(f"\n2. Container running now:   {container_id()}")

    print("\n3. Remove the container (stop + delete it)")
    compose("rm", "--stop", "--force", SERVICE)
    print(f"   Container now:            {container_id()}")

    print("\n4. Recreate it from the same image (waits for the health check)")
    compose("up", "--detach", "--wait", SERVICE)
    print(f"   New container:            {container_id()}")

    print(f"\n5. Retrieve the record from the NEW container: GET /threats/{threat_id}")
    fetched = requests.get(f"{URL}/threats/{threat_id}", headers=headers, timeout=10)
    show("fetched", fetched)

    same = fetched.status_code == 200 and fetched.json()["data"] == created.json()["data"]
    print("\nResult:", "SAME record after the container was replaced - the data lives on the "
                       "named volume 'threat-data'" if same else "record NOT found")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
