# Controlled traffic for the Operational Monitoring Dashboard demonstration (Enhancement 2)
# Omar Tabsh - 202400798
#
#   python -m scripts.omar.monitoring_traffic --rounds 40
#
# Sends a fixed, repeatable mix of requests to the Audit Logging container (127.0.0.1:15005) so the
# Grafana panels have something to show. Only status codes are printed (never tokens).

import argparse
import collections
import time

import requests

from scripts.omar.demo_request import token_for

BASE = "http://127.0.0.1:15005"


def main(rounds, pause):
    admin = {"Authorization": f"Bearer {token_for('admin')}"}
    auditor = {"Authorization": f"Bearer {token_for('auditor')}"}
    user = {"Authorization": f"Bearer {token_for('user')}"}
    severities = ["Information", "Information", "Warning", "Critical"]
    statuses = collections.Counter()
    for i in range(rounds):
        plan = [
            ("POST", "/logs", admin, {"user_id": 1 + i % 5, "action": "MONITORING_DEMO", "related_service": "Audit Logging",
                                      "description": f"Controlled monitoring traffic {i}", "severity": severities[i % 4]}),
            ("GET", "/logs", auditor, None),
            ("GET", f"/logs/search?severity={severities[i % 4]}", auditor, None),
            ("GET", "/logs/user/1", auditor, None),
            ("GET", "/logs", user, None),                       # 403: regular users cannot read logs
            ("GET", "/logs/987654", auditor, None),             # 404
        ]
        if i % 4 == 0:
            plan.append(("GET", "/logs", {}, None))             # 401: no credentials
            plan.append(("GET", "/logs/search?date=bad-date", auditor, None))   # 400
        for method, path, headers, body in plan:
            response = requests.request(method, BASE + path, headers=headers, json=body, timeout=10)
            statuses[response.status_code] += 1
        time.sleep(pause)
    total = sum(statuses.values())
    print(f"Omar Tabsh - controlled traffic to the Audit Logging service: {total} requests in {rounds} rounds")
    for status, count in sorted(statuses.items()):
        print(f"  HTTP {status}: {count}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=40)
    parser.add_argument("--pause", type=float, default=0.5)
    args = parser.parse_args()
    main(args.rounds, args.pause)
