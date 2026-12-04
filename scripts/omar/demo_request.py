# Send one request to the Docker demo and print the status and JSON body (never the token)
# Omar Tabsh - 202400798
#
#   python -m scripts.omar.demo_request GET http://127.0.0.1:15004/threats/1 --role admin
#   python -m scripts.omar.demo_request POST http://127.0.0.1:15004/threats --role admin --json '{"...": "..."}'
#
# Tokens come from the local environment written by scripts.omar.postman_environment.

import argparse
import json
from pathlib import Path

import requests

ENVIRONMENT = Path(__file__).resolve().parents[2] / "deploy" / "omar" / "secrets" / "postman-environment.json"


def token_for(role):
    values = json.loads(ENVIRONMENT.read_text(encoding="utf-8"))["values"]
    return next(v["value"] for v in values if v["key"] == f"{role}_token")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("method")
    parser.add_argument("url")
    parser.add_argument("--role", choices=["admin", "analyst", "auditor", "user"])
    parser.add_argument("--json")
    parser.add_argument("--keys", help="comma-separated top-level data keys to show (default: whole body)")
    args = parser.parse_args()
    headers = {"Authorization": f"Bearer {token_for(args.role)}"} if args.role else {}
    response = requests.request(args.method, args.url, headers=headers, json=json.loads(args.json) if args.json else None,
                                timeout=30)
    print(f"{args.method} {args.url}  (role: {args.role or 'none'}; Authorization header not shown)")
    print(f"HTTP {response.status_code} {response.reason}  Retry-After: {response.headers.get('Retry-After', '-')}")
    try:
        body = response.json()
        if args.keys and isinstance(body.get("data"), dict):
            body["data"] = {k: v for k, v in body["data"].items() if k in args.keys.split(",")}
        print(json.dumps(body, indent=2)[:3500])
    except ValueError:
        print(response.text[:1500])


if __name__ == "__main__":
    main()
