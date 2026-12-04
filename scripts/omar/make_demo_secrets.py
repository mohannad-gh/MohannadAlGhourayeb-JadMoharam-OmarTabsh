# Create the runtime secrets for Omar Tabsh's Docker demo (compose.omar.yaml)
# Omar Tabsh - 202400798
#
#   python -m scripts.omar.make_demo_secrets            create missing secret files
#   python -m scripts.omar.make_demo_secrets --rotate   replace all of them (then: docker compose up -d)
#
# Files go to deploy/omar/secrets/ which is git-ignored. Values are random and never printed.

import argparse
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SECRETS_DIR = ROOT / "deploy" / "omar" / "secrets"
NAMES = ("jwt_secret_key", "service_api_key", "metrics_token", "grafana_admin_password")


def main(rotate=False):
    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        path = SECRETS_DIR / f"{name}.txt"
        if path.exists() and not rotate:
            print(f"kept     {path.relative_to(ROOT)}")
            continue
        path.write_text(secrets.token_hex(32), encoding="utf-8")
        print(f"written  {path.relative_to(ROOT)} (64 random hex characters)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rotate", action="store_true")
    main(parser.parse_args().rotate)
