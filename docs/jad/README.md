# Jad Moharam — Sprint II

This branch extends `jad-moharam` at `ede132d`. It covers Incident Management (3), Notifications and Alerts (8), and Security Playbooks and Response Automation (9). The implementation and evidence were prepared with Codex on the local Windows machine. The report describes the exact workloads, assumptions, and results.

## Build and test

Use Python 3.12, GNU Make, and a fresh virtual environment on PATH. Run these commands from the repository root, replacing the service directory with each of `incidents`, `notifications`, and `playbooks`.

```sh
python -m pip install -r requirements-jad-dev.txt
cd services/incidents
make clean install build test package
```

The archive under each service's `target` includes its runtime code, shared helpers, SQLite schema, runtime requirements and Dockerfile. Extract it and build with the extracted directory as the Docker context. For the complete team regression, return to the repository root, install `requirements.txt`, then run:

```sh
python -m pip install -r requirements.txt
python -m pytest -q --cov=services.incidents --cov=services.notifications --cov=services.playbooks --cov=common.jad_support --cov-report=term-missing
```

## Start the local demonstration

Set independent random values for `JWT_SECRET_KEY` and `SERVICE_API_KEY` in the local environment. All containers and the Postman runner use the same values. To generate a value locally, use `python -c "import secrets; print(secrets.token_hex(48))"`. Keep credentials out of tracked files. Optional host port overrides are `INCIDENTS_PORT`, `NOTIFICATIONS_PORT`, and `PLAYBOOKS_PORT`. The recorded run used 18503, 18508 and 18509.

```sh
docker compose -f compose.jad.yaml up --build -d
docker compose -f compose.jad.yaml ps -a
docker compose -f compose.jad.yaml logs incidents notifications playbooks
python -m scripts.jad_postman_run
docker compose -f compose.jad.yaml stop
```

The one-shot seed container populates a dedicated named volume with synthetic users and an asset. It refuses an existing non-demo database. The audit container uses the team's real audit implementation, and inter-service calls use Compose DNS. The original login and assets services are outside this demonstration. The local runner signs short-lived fixture tokens, starts disposable HTTP servers for the 500 and 503 cases, runs the checked-in collection with Postman CLI, and exports response bodies without authorization headers. It requires Postman CLI on PATH. Persistent demo records accumulate on successive runs.

## Repeat the profiles

Use a separate directory for the baseline and a temporary database for each run. From the branch checkout:

```sh
git worktree add --detach ../jad-sprint1-profile ede132d
python scripts/profile_jad.py incidents --source ../jad-sprint1-profile
python scripts/profile_jad.py incidents --source .
```

Repeat both commands for `notifications` and `playbooks`. Each process seeds a new SQLite file, warms the endpoint and reports the median of five batches, CPU time, cProfile call totals, line-level measurements, sampled resident memory, traced Python peak and a SHA-256 of the response. Comparing digests checks that responses for the measured requests match across versions.

## Evidence

The report embeds screenshots beside the relevant operation. Full stdout, coverage JSON, Pytest XML, Docker logs and Postman requests and responses are under `evidence/`. Postman panels were captured from its locally generated HTML report. The full HTML export can contain authorization headers and is for private local use.
