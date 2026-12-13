# 5-minute demo: what to say and click (Omar Tabsh)

Deck: `Omar-Tabsh-Sprint-I-II-Demo.pptx` (7 slides). The target is about 2:30 of slides and 2:30 of live demo.
Slide 6 (Docker + 500 error) is a backup. Skip it if you are short on time, because you show Docker live anyway.

## Before the professor arrives (10 min earlier)

1. Double-click `demo-0-start-all.cmd`. All six containers should show **Up**, and the three services should show **(healthy)**.
2. Open these windows, one per Alt+Tab stop, in this order:
   - PowerPoint, slide 1
   - Docker Desktop, Containers tab, project `omar-sprint2-demo`
   - Postman, collection "Omar Tabsh - Sprint II", Variables tab **closed**, so no tokens are on screen
   - Browser tab 1: the GitHub branch page, https://github.com/mohannad-gh/MohannadAlGhourayeb-JadMoharam-OmarTabsh/tree/omar-sprint-2
   - Browser tab 2: the Grafana dashboard, http://127.0.0.1:13000/d/omar-audit-logging (time range "Last 15 minutes", refresh 5s)
3. Send one request in Postman to check the tokens still work. If you get **401 "Invalid / expired token"**, run:
   `python -m scripts.omar.postman_environment` with `DEMO_TOKEN_MINUTES=4320`, then paste the new values into the collection variables.
4. Turn off notifications. Close anything that shows passwords or tokens.

---

## Script

### Slide 1: title (0:00 to 0:20)
> "Hi, I'm Omar Tabsh. In our Security Incident Detection and Response System I own three services:
> Threat Intelligence, Security Audit Logging and Security Reports. I'll show what I built in Sprint I,
> what I added in Sprint II, and then demo it live."

### Slide 2: Sprint I (0:20 to 1:00)
> "In Sprint I I built 18 APIs across these three services, using Flask and SQLite with JWT role checks.
> **Threat Intelligence** stores indicators: IPs, domains and hashes. It validates their format and rejects
> duplicates with a 409.
> **Audit Logging** is append-only. There is no update route, and a SQLite trigger blocks any change, so
> logs can't be tampered with. Even deleting a log writes a LOG_DELETED record.
> **Security Reports** stores nothing. It builds every report live by calling the other services'
> APIs with the caller's own token.
> I also wrote the shared `common` package that all nine services use: JWT checks, roles, the audit client
> and one JSON error format. On GitHub that's 8 commits and two pull requests merged into main."

### Slide 3: Sprint II overview (1:00 to 1:30)
> "For Sprint II I applied all six requirements to my three services, on my branch `omar-sprint-2`.
> PyBuilder and a Makefile build each service into a wheel and a deploy zip. I added 93 pytest tests, and
> the whole team suite passes, 313 out of 313. Each service runs in its own non-root Docker container.
> I profiled and optimized each one, every status code is demonstrated in Postman, and I added one
> enhancement per service."

### Slide 4: profiling (1:30 to 2:00)
> "I measured before changing anything. The bottlenecks were different in each service.
> In Threat Intelligence one insert opened three database connections, so I made it one: **26% faster**.
> In Audit Logging the date search did a full table scan. Rewriting it as a range lets SQLite use the
> index: **72% faster**. Reports fetched its four sources one after another, so now it fetches them in
> parallel: **57% faster**. The output is byte-for-byte identical before and after, which I checked with a hash."

### Slide 5: enhancements (2:00 to 2:30)
> "The three enhancements: an **external threat feed** that imports indicators, normalizes them and skips
> duplicates. A **monitoring dashboard**, where Audit Logging exposes Prometheus metrics and Grafana graphs
> them. And a **circuit breaker** in Reports, so that if a service it depends on goes down, it stops
> waiting and fails fast. Let me show you."

### Live demo (2:30 to 4:40)

**1. Docker (about 20 s).** Alt+Tab to Docker Desktop.
> "Everything runs in Docker Compose: my three services, the mock feed, Prometheus and Grafana.
> Health checks are green, and data is kept in named volumes. Secrets are mounted as files, never baked
> into the image."

**2. Postman status codes (about 40 s).** Folder *Threat Intelligence (Service 4)*:
- `TI - 400 invalid IP address`, then Send: **400**, "the IP format is validated"
- `TI - 401 no credentials`, then Send: **401**, "no token"
- `TI - 403 analyst deletes a threat`, then Send: **403**, "valid token, wrong role. 401 and 403 are different on purpose"
- `TI - 404 unknown threat`, then Send: **404**
> "The 500 and 503 cases are in the collection too. A 500 shows only a reference number,
> never the stack trace."

**3. Threat feed (about 25 s).** Folder *Enhancement 1*:
- `Feed - 200 preview (analyst)`: "it shows what would be accepted, rejected and skipped as duplicates, and stores nothing"
- (optional) `Feed - 200 re-import (duplicates only)`: "importing again adds nothing, because duplicates are skipped"

**4. Grafana (about 15 s).** Alt+Tab to the browser, Grafana tab.
> "These requests now show up here: request rate, latency, and the 401s and 403s in the
> access-denied panel. Prometheus scrapes the service every 5 seconds."

**5. Circuit breaker (about 40 s).**
- Double-click `demo-1-stop-threat-intelligence.cmd`. "I'm killing Threat Intelligence."
- Postman, *Enhancement 3*, `Breaker - 503 upstream unreachable`: Send **3 times**, "each one is a failure"
- Send it a 4th time. The message changes to **"circuit open, failing fast"** with a `Retry-After`.
> "Now Reports doesn't even try. It answers immediately instead of making every user wait for a timeout."
- `Breaker - 200 circuit states`: show `"state": "open"` for threats
- Double-click `demo-2-start-threat-intelligence.cmd`, wait about 20 s, then `Breaker - 200 recovered report`: **200**
> "After the cooldown one trial request goes through. It succeeds, so the circuit closes again by itself."

### Close (4:40 to 5:00)
> "The code, tests, Dockerfiles, Postman collection and profiling evidence are all on GitHub on
> `omar-sprint-2`. Thank you. Happy to take questions."

(If you have time, switch to the GitHub tab and scroll the commit list.)

---

## Likely questions, with short answers

- **Why 401 vs 403?** 401 means we don't know who you are (missing or invalid token). 403 means we know who you are, but your role isn't allowed.
- **Why is the 500 message so vague?** So internals (SQL, paths, stack traces) never leak to a client. The reference ID matches the server log, so a developer can still find the cause.
- **When do you return 503?** When the database is locked or a dependency is down. It means a temporary condition, so we include `Retry-After`.
- **How did you choose the breaker numbers?** It opens after 3 consecutive failures and tries again after 20 s. With short timeouts, one dead service costs at most a few slow requests.
- **How do you know the optimization didn't change behaviour?** The same workload runs on the old and new code, and the output's SHA-256 is identical. All 313 tests pass as well.
- **Where are the secrets?** In files under `deploy/omar/secrets/`, which is git-ignored, and mounted through Compose `secrets:`. Nothing is in the image or the repository.
- **Is the threat feed real?** It's a mock feed with synthetic data, so the demo is repeatable and offline. It also has fault modes (slow, invalid JSON) to show the 503 and 502 cases.
- **Coverage?** Threat Intelligence 95%, Audit Logging 96%, Security Reports 96%.
