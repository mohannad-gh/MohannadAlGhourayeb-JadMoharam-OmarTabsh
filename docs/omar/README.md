# Omar Tabsh — Sprint II (Services 4, 5 and 6)

Branch `omar-sprint-2` starts from the submitted Sprint I integration commit `ede132d` (branch
`jad-moharam`), which contains Omar Tabsh's Threat Intelligence (5004), Security Audit Logging (5005)
and Security Reports (5006) services exactly as submitted. Sprint I code was not redeveloped; the
Sprint II work adds build automation, tests, containers, profiling-driven optimizations, status-code
handling and three professional enhancements:

| Enhancement | Owner | Target service |
|---|---|---|
| External Threat-Intelligence Feed (`GET /threats/feed/preview`, `POST /threats/feed/import`) | Omar Tabsh | Threat Intelligence |
| Operational Monitoring Dashboard (Prometheus `GET /metrics` + Grafana) | Omar Tabsh | Security Audit Logging |
| Circuit Breaker (per upstream, `GET /reports/circuits`) | Omar Tabsh | Security Reports |

The Word report is `docs/omar/Sprint II - Omar Tabsh.docx`. Evidence: `docs/omar/evidence/` (full
command transcripts, profiling JSON, pytest JUnit XML, coverage) and `docs/omar/screenshots/`.

## 1. Build (PyBuilder + Makefile), per service

```sh
python -m pip install -r requirements-omar-dev.txt
cd services/threat_intelligence        # or audit_logging / security_reports
make clean install build test package
```

`build.py` stages only the code the service needs (its package + the shared `common/` modules), then
PyBuilder builds a wheel and an sdist (`target/dist/...`) and a deployable zip. `make package` lists
every packaged file and checks that the required runtime files are present.

## 2. Tests

```sh
python -m pytest tests/omar_sprint2 -q                       # Sprint II suites for the three services
python -m pytest -q                                           # full team regression
```

All tests use temporary SQLite files and local servers on free ports.

## 3. Docker

```sh
python -m scripts.omar.make_demo_secrets                     # random secrets -> deploy/omar/secrets (git-ignored)
docker compose -f compose.omar.yaml up --build -d
docker compose -f compose.omar.yaml ps
```

Ports (127.0.0.1): 15004 Threat Intelligence, 15005 Audit Logging, 15006 Security Reports,
18080 mock feed, 19090 Prometheus, 13000 Grafana. Secrets are mounted files (`*_FILE` variables);
images refuse to start with development secrets (`REQUIRE_SECRETS=1`). Data lives in named volumes
`audit-data` and `threat-data`. Rotate credentials with `--rotate`, then `docker compose up -d`.

Fault instances for the 500/503 demonstrations (separate disposable volumes, no test triggers in the
services): `compose.omar-faults.yaml` with the `db-fault` fixture (`lock` / `break` / `repair`).

## 4. Profiling

```sh
git worktree add --detach ../omar435-baseline ede132d
python scripts/omar/profile_service.py threat_intelligence --source ../omar435-baseline --label before
python scripts/omar/profile_service.py threat_intelligence --source . --label after
```

Same for `audit_logging` and `security_reports`. Each run: 1 warm-up + 5 timed batches (median),
cProfile, line_profiler, memory_profiler + tracemalloc, and a SHA-256 of the normalized responses to
confirm the optimized code returns the same output.

## 5. Postman

`postman/Omar-Tabsh-Sprint-II.postman_collection.json` (no credentials). Create a local environment
with short-lived demo tokens: `python -m scripts.omar.postman_environment` (written to the git-ignored
secrets folder) and import both into Postman.
