# Requirement 3 evidence: build, run, inspect, restart and persistence of the Docker deployment
# Omar Tabsh - 202400798
#   python -m scripts.omar.evidence.run_docker_evidence
import os
import sys

from scripts.omar.evidence.capture_console import capture

os.environ["OMAR_SNAPSHOTS"] = "1"
COMPOSE = "docker compose -f compose.omar.yaml"
PY = f'"{sys.executable}"'
DEMO = f"{PY} -m scripts.omar.demo_request"
NETWORK_DEMO = ('{"threat_type": "IP Address", "threat_value": "198.51.100.77", '
                '"description": "Docker network demonstration indicator", "severity": "Critical", '
                '"source": "Omar Tabsh Docker demo"}')
KNOWN = ('{"threat_type": "Domain", "threat_value": "persistence-check.example", '
         '"description": "Known record used to prove persistence across restarts", "severity": "High", '
         '"source": "Omar Tabsh Docker demo"}')
STEPS = [
    ("docker-secrets", f"{PY} -m scripts.omar.make_demo_secrets && {PY} -m scripts.omar.postman_environment"),
    ("docker-build", f"{COMPOSE} build --progress plain"),
    ("docker-images", 'docker image ls --filter "reference=omar-sprint2/*" '
                      '--format "table {{.Repository}}\\t{{.Tag}}\\t{{.ID}}\\t{{.CreatedSince}}\\t{{.Size}}"'),
    ("docker-up", f"{COMPOSE} up -d --wait"),
    ("docker-known-record", f"{DEMO} POST http://127.0.0.1:15004/threats --role admin --json \"{KNOWN.replace(chr(34), chr(92) + chr(34))}\""),
    ("docker-ps", f'{COMPOSE} ps --format "table {{{{.Service}}}}\\t{{{{.Image}}}}\\t{{{{.Status}}}}\\t{{{{.Ports}}}}"'),
    ("docker-network", 'docker network inspect omar-sprint2-demo_omar-backend --format '
                       '"{{range .Containers}}{{.Name}}  {{.IPv4Address}}{{println}}{{end}}" && '
                       f'{COMPOSE} exec -T security-reports python -c "import socket; '
                       "[print(n, '->', socket.gethostbyname(n)) for n in ('threat-intelligence', 'audit-logging', 'threat-feed')]\""),
    ("docker-call-create", f"{DEMO} POST http://127.0.0.1:15004/threats --role admin --json \"{NETWORK_DEMO.replace(chr(34), chr(92) + chr(34))}\""),
    ("docker-call-audit", f"{DEMO} GET \"http://127.0.0.1:15005/logs/search?action=THREAT_CREATED\" --role auditor"),
    ("docker-call-report", f"{DEMO} GET http://127.0.0.1:15006/reports/threats --role auditor --keys total_threats,threats_by_severity,data_sources"),
    ("docker-logs", f"{COMPOSE} logs --tail 8 threat-intelligence audit-logging security-reports"),
    ("docker-stop-start", f"{COMPOSE} stop threat-intelligence && {COMPOSE} ps -a threat-intelligence && "
                          f"{COMPOSE} start threat-intelligence && {COMPOSE} ps threat-intelligence"),
    ("docker-persistence", f"{DEMO} GET \"http://127.0.0.1:15004/threats/search?threat_value=persistence-check\" --role admin && "
                           "echo [[snapshot:before]] && echo [[clear]] && "
                           f"{COMPOSE} down && {COMPOSE} up -d --wait && docker volume ls --filter name=omar-sprint2-demo && "
                           "echo [[snapshot:down-up]] && echo [[clear]] && "
                           f"{DEMO} GET \"http://127.0.0.1:15004/threats/search?threat_value=persistence-check\" --role admin"),
    ("docker-secrets-check", 'docker image inspect omar-sprint2/threat_intelligence:2.0 --format "Image env: {{json .Config.Env}}" && '
                             f'{COMPOSE} exec -T threat-intelligence python -c "import os; '
                             "[print(k, '=', v) for k, v in sorted(os.environ.items()) if 'KEY' in k or 'TOKEN' in k]\" && "
                             f'{COMPOSE} exec -T threat-intelligence ls -l /run/secrets && '
                             f'{COMPOSE} exec -T threat-intelligence sh -c "echo test >> /run/secrets/jwt_secret_key || echo write refused: secrets are read-only"'),
]

selected = sys.argv[1:]
for name, command in STEPS:
    if selected and name not in selected:
        continue
    capture(name, ".", [command], show=command.replace(PY, "python").replace(sys.executable, "python"))
