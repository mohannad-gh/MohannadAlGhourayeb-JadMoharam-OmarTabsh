# Mohannad Al Ghourayeb — Sprint II

Start in the repository root. Python 3.13, GNU Make, Git, Docker Compose v2 and the Postman CLI were used. The three Flask apps retain their original script entry points and routes. The new Compose file runs Mohannad's three services on one network, independently of the other six.

```sh
python3 -m venv .venv
. .venv/bin/activate
for s in users assets vulnerabilities; do (cd services/$s && make install build test package); done
python -m pip install -r requirements.txt
python -m pytest -q
```

Each service's PyBuilder project declares runtime dependencies and packages the app, models, dependency manifest and Dockerfile. The Make targets install service and development dependencies, run PyBuilder, run isolated Pytest cases with coverage, list the packaged files, and clean generated build outputs. The root suite exercises existing team integrations. Service tests run separately because the Sprint I apps use the same standalone module names.

```sh
export JWT_SECRET_KEY="$(openssl rand -hex 32)"
docker compose -f compose.mohannad.yaml up -d --build
docker compose -f compose.mohannad.yaml ps
docker compose -f compose.mohannad.yaml logs --tail 5
docker compose -f compose.mohannad.yaml down
```

Users, Assets and Vulnerabilities listen on ports 5001, 5002 and 5007. Override their host mappings using USERS_PORT, ASSETS_PORT or VULNERABILITIES_PORT. Each service has its own named SQLite volume. Share the same signing key with other Sprint I services when integrating. Set DATABASE_URL to select an existing database for standalone use. Startup applies nonunique SQLite indexes idempotently. Back up existing databases before deployment. The default Gunicorn configuration uses a single threaded worker process per service. The Users login quota is per client IP and process; restarts clear it. Set LOGIN_RATE_LIMIT before launch. A deployment behind a proxy or across multiple workers requires an appropriate client identity and shared limiter storage.

## Reproduce the measurements

```sh
for s in users assets vulnerabilities; do
  for r in before after; do python scripts/mohannad/profile_service.py "$s" "$r"; done
done
python scripts/mohannad/demo.py
```

The profiling script loads the Sprint I source from commit 43c03a2 or uses the working tree for the after run. It seeds temporary databases, warms each route, measures five batches, and runs the same workload separately under cProfile, line_profiler and memory_profiler. Coverage comes from the service tests. The Docker demo creates its own Compose project and isolated volumes, uses ports 18001, 18002 and 18007, seeds synthetic users, generates short-lived local environment files and uses the checked-in Postman collection. The 500 scenario temporarily renames a fixture table. The 503 scenario holds an exclusive SQLite lock. Each scenario is isolated and the demo removes its own volumes on exit. Never perform these fault demonstrations on real data.

The reports in evidence/ are execution transcripts from this checkout. Refresh them after changing implementations or environment. The Word report covers Mohannad's contribution for inclusion in the team submission.
