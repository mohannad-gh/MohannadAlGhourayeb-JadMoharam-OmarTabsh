# Write a LOCAL Postman environment with short-lived demo tokens (never committed)
# Omar Tabsh - 202400798
#
#   python -m scripts.omar.postman_environment
#
# The Users service (login) belongs to Mohannad Al Ghourayeb and is not part of this demo
# project, so tokens are signed with the demo deployment's JWT secret file using the shared
# create_token() helper. They expire after 120 minutes. Output: deploy/omar/secrets/postman-environment.json

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SECRETS = ROOT / "deploy" / "omar" / "secrets"


def main():
    os.environ["JWT_SECRET_KEY_FILE"] = str(SECRETS / "jwt_secret_key.txt")
    os.environ["SERVICE_API_KEY_FILE"] = str(SECRETS / "service_api_key.txt")
    import jwt
    from common import config
    from common.auth import create_token   # imported after the secret files are selected
    roles = {"admin": 1, "analyst": 2, "user": 3, "auditor": 4}
    minutes = int(os.environ.get("DEMO_TOKEN_MINUTES", "120"))
    values = []
    for role, user_id in roles.items():
        claims = jwt.decode(create_token(user_id, f"demo_{role}", role, expires_minutes=minutes),
                            config.JWT_SECRET_KEY, algorithms=[config.JWT_ALGORITHM])
        # A distinct "kid" header per role: Postman's secret scanner otherwise treats the identical
        # JWT header segment of every token as one secret and replaces it inside the other tokens.
        token = jwt.encode(claims, config.JWT_SECRET_KEY, algorithm=config.JWT_ALGORITHM,
                           headers={"kid": f"omar-demo-{role}"})
        values.append({"key": f"{role}_token", "value": token, "type": "secret", "enabled": True})
    values.append({"key": "metrics_token", "value": (SECRETS / "metrics_token.txt").read_text().strip(),
                   "type": "secret", "enabled": True})
    environment = {"name": "Omar Tabsh Sprint II - local Docker demo", "values": values,
                   "_postman_variable_scope": "environment"}
    path = SECRETS / "postman-environment.json"
    path.write_text(json.dumps(environment, indent=2), encoding="utf-8")
    print(f"Wrote {path.relative_to(ROOT)} ({len(values)} secret variables, values not shown)")


if __name__ == "__main__":
    main()
