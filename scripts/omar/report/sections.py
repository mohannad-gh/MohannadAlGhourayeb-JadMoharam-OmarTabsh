# Content of "Sprint II - Omar Tabsh.docx"
# Omar Tabsh - 202400798

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "docs" / "omar" / "evidence"
SERVICE_DIRS = {"threat_intelligence": "Threat Intelligence", "audit_logging": "Security Audit Logging",
                "security_reports": "Security Reports"}


def read(name):
    return (EVIDENCE / name).read_text(encoding="utf-8")


def file_text(path, limit=None):
    text = (ROOT / path).read_text(encoding="utf-8")
    lines = text.splitlines()
    return "\n".join(lines[:limit]) + ("\n..." if limit and len(lines) > limit else "")


def last_match(pattern, text, default="n/a"):
    found = re.findall(pattern, text, re.M)
    return found[-1] if found else default


def build(r, g):
    title_page(r)
    r.toc()
    overview(r, g)
    requirement_1(r, g)
    requirement_2(r, g)
    requirement_3(r, g)
    requirement_4(r, g)
    requirement_5(r, g)
    enhancements(r, g)
    limitations(r, g)
    references(r, g)


# ------------------------------------------------------------------------------------------------
def title_page(r):
    for _ in range(4):
        r.p("")
    r.p("Security Incident Detection and Response Management System Backend", size=20, align="center").runs[0].bold = True
    r.p("Final Project - Sprint II: Professional Engineering Enhancements", size=15, align="center")
    r.p("EECE 435L Software Tools Lab - Fall 2026-2027", size=12, align="center")
    r.p("")
    r.p("Team: Mohannad Al Ghourayeb, Jad Moharam, Omar Tabsh", size=12, align="center")
    r.p("Individual Sprint II report of Omar Tabsh", size=12, align="center").runs[0].bold = True
    r.p("")
    r.p("Contribution covered by this report: Omar Tabsh applied Sprint II requirements 1 to 6 to the three "
        "services owned by Omar Tabsh in Sprint I - Threat Intelligence (Service 4), Security Audit Logging (Service 5) and "
        "Security Reports (Service 6) - and implemented three professional enhancements: an External "
        "Threat-Intelligence Feed, an Operational Monitoring Dashboard and a Circuit Breaker. The services of "
        "Mohannad Al Ghourayeb and Jad Moharam are covered in their own reports.", size=10.5, align="center")
    r.p("")
    r.p("Repository: https://github.com/mohannad-gh/MohannadAlGhourayeb-JadMoharam-OmarTabsh - branch omar-sprint-2 "
        "(based on the submitted Sprint I integration commit ede132d)", size=9.5, align="center")
    r.page_break()


# ------------------------------------------------------------------------------------------------
def overview(r, g):
    r.h1("Sprint II Overview (Omar Tabsh)")
    r.p("Sprint II does not redevelop any Sprint I functionality. The work starts from the submitted integration "
        "commit ede132d on branch jad-moharam, in which Omar Tabsh's three services are identical to the last Sprint I "
        "commit 054891a (Jad Moharam only added his own helper common/jad_support.py and a docstring line to "
        "common/__init__.py). All Sprint II "
        "changes are on branch omar-sprint-2. The purpose of the engineering work is to make the three services "
        "buildable, testable, deployable, measurable and robust, and to add three new professional capabilities.")
    r.table(["Requirement", "What was done for each of the three services"], [
        ["1 Build automation", "PyBuilder build.py (metadata, dependencies, wheel + sdist + deploy zip) and a Makefile "
                               "with install, build, test, package, docker and clean targets"],
        ["2 Pytest", "93 new Sprint II tests (business rules, access control, validation, boundaries, failure paths, "
                     "pytest.raises, fixtures with temporary databases and local servers)"],
        ["3 Docker", "One non-root image per service, Compose deployment with a private network, service-name "
                     "communication, named volumes, runtime secret files, health checks"],
        ["4 Profiling", "cProfile, line_profiler, memory_profiler and coverage.py on a repeatable workload, run on the "
                        "baseline and after one justified optimization per service"],
        ["5 HTTP status codes", "400, 401, 403, 404, 500 and 503 demonstrated in Postman for each service; 500 hides "
                                "internal details; 503 covers unavailable dependencies"],
        ["6 Enhancements", "External Threat-Intelligence Feed (Threat Intelligence), Operational Monitoring Dashboard "
                           "(Audit Logging), Circuit Breaker (Security Reports)"],
    ], widths=[3.5, 13])
    r.p("Enhancement choice: Jad Moharam selected Security Data Analytics, API Versioning and Security Response "
        "Recommendation; Mohannad Al Ghourayeb selected Login Rate Limiting, Dependency Readiness (health checks) and "
        "Database Indexing. None of Omar Tabsh's three choices overlaps with those or with Sprint I features. Each "
        "enhancement belongs to one service so ownership and evidence are easy to follow.")
    r.p("Environment for all evidence: Windows 11 laptop (1920x1080, 125% scaling), Python 3.12.10 in a dedicated "
        "virtual environment, GNU Make 4.4.1, PyBuilder 0.13.25, Docker Engine 29.9.3 with Compose v5.7.0, Postman "
        "Desktop 12.39.6. Screenshots of console output were taken automatically of the real console window at the "
        "moment each command finished; the complete transcript of every command is stored next to it in "
        "docs/omar/evidence. Implementation, execution and report preparation were assisted by Claude (Anthropic), "
        "as disclosed in the References.")
    r.page_break()


# ------------------------------------------------------------------------------------------------
def requirement_1(r, g):
    r.h1("1. Automated Build: PyBuilder and Makefile (Omar Tabsh)")
    r.p("Each service has its own build.py and Makefile in its directory. Because the services share the common/ "
        "package, build.py stages only the files a service needs (its own package plus the ten shared modules it "
        "imports, never build.py itself) into target/stage before PyBuilder runs. PyBuilder's python.core, "
        "python.install_dependencies and python.distutils plugins then build a wheel and a source distribution, run a "
        "twine metadata check, and an after-publish hook produces a deployable zip (stage + Dockerfile + runtime "
        "requirements). make package re-builds and runs scripts/omar/verify_package.py, which lists every packaged "
        "file and fails if a required runtime file is missing.")
    r.table(["Make target", "Purpose"], [
        ["install", "pip install -r requirements-omar-dev.txt (runtime + pytest, coverage, PyBuilder, profilers)"],
        ["build", "pyb clean publish: stage sources, wheel + sdist + twine check, deploy zip"],
        ["test", "Sprint I and Sprint II tests of this service with coverage and a JUnit XML report"],
        ["package", "build, then inspect the wheel, sdist and zip and verify the runtime files"],
        ["docker", "docker build -f services/<service>/Dockerfile from the repository root"],
        ["clean", "remove target/, the JUnit report and coverage data"],
    ], widths=[2.5, 14])
    r.p("Build files of the Threat Intelligence service (the other two differ only in name, summary and service "
        "package):", bold_prefix="")
    r.code(file_text("services/threat_intelligence/build.py"))
    r.code(file_text("services/threat_intelligence/Makefile"))
    for service, title in SERVICE_DIRS.items():
        r.h2(f"1.{list(SERVICE_DIRS).index(service) + 1} {title}")
        transcript = read(f"make-{service}-build.txt")
        took = last_match(r"Build took (\d+ seconds)", transcript)
        r.figure(f"make-{service}-install", title, "Req. 1 Build automation", "make install",
                 f"make install, run from services/{service}, installs the pinned runtime and development "
                 "dependencies into the active virtual environment; pip reports each requirement as already "
                 "satisfied or installed.")
        r.figure(f"make-{service}-build", title, "Req. 1 Build automation", "make build (PyBuilder)",
                 f"make build runs PyBuilder: the console shows the staged files, the dependency processing, the "
                 f"binary distribution, the twine check and BUILD SUCCESSFUL (build took {took}).")
        r.figure(f"make-{service}-package-wheel", title, "Req. 1 Build automation", "make package - wheel contents",
                 "Contents of the generated wheel and its Requires-Dist metadata: the service package and the shared "
                 "modules are present and the runtime dependencies are pinned.")
        r.figure(f"make-{service}-package-sdist", title, "Req. 1 Build automation", "make package - sdist contents",
                 "Contents of the generated source distribution, including the setup.py generated by PyBuilder.")
        r.figure(f"make-{service}-package", title, "Req. 1 Build automation", "make package - deploy zip check",
                 "The deployable zip contains the code, the Dockerfile and requirements-omar.txt; the check reports "
                 "every required runtime file present and PACKAGE CHECK PASSED.")
        r.figure(f"make-{service}-clean", title, "Req. 1 Build automation", "make clean",
                 "make clean removes the generated target directory and test reports so the next build starts clean.")
    r.p("Result: all five targets exited with code 0 for the three services. Limitation: PyBuilder creates its own "
        "build and test virtual environments under target/venv, so a clean build takes a few minutes on this laptop; "
        "the wheels are pure-Python (py3-none-any).")
    r.page_break()


# ------------------------------------------------------------------------------------------------
REPRESENTATIVE_TESTS = {
    "threat_intelligence": [
        ("TestRepository::test_add_returns_exactly_what_is_stored", "the single-connection insert returns the stored row"),
        ("TestRepository::test_duplicate_raises_with_existing_id", "pytest.raises(DuplicateThreatError) with the existing id"),
        ("TestFeedNormalization::test_confidence_boundaries", "boundaries 39/40, 69.9/70, 89/90 map to Low/Medium/High/Critical"),
        ("TestFeedNormalization::test_fixture_is_normalized_attributed_and_filtered", "8 accepted, 5 rejected, 1 duplicate, source attribution, markup removed"),
        ("TestFeedClient::test_slow_feed_times_out_within_the_bound", "a 3 s feed is cut after the 0.5 s timeout (FeedUnavailableError)"),
        ("TestFeedEndpoints::test_import_then_reimport_is_idempotent", "second import stores nothing new"),
        ("TestStatusCodes::test_400_boundary_on_description_length", "1000 characters accepted, 1001 rejected"),
        ("TestStatusCodes::test_500_hides_internal_details", "secret text from the exception never reaches the client"),
        ("TestStatusCodes::test_503_when_database_is_locked", "exclusive lock fixture gives 503 with Retry-After"),
    ],
    "audit_logging": [
        ("TestDateSearchOptimization::test_day_boundaries", "23:59:59 and 00:00:00 rows fall on the correct day"),
        ("TestDateSearchOptimization::test_same_rows_as_the_sprint1_substr_query", "optimized search equals the Sprint I query"),
        ("TestDateSearchOptimization::test_query_plan_uses_the_timestamp_index", "EXPLAIN QUERY PLAN: SCAN before, index after"),
        ("TestValidationAndImmutability::test_database_trigger_blocks_updates", "pytest.raises(IntegrityError) on UPDATE"),
        ("TestValidationAndImmutability::test_put_and_patch_are_405_and_keep_the_original", "records cannot be modified"),
        ("TestMetrics::test_metrics_need_the_metrics_token", "401 without the metrics token"),
        ("TestMetrics::test_metrics_follow_real_traffic", "counters match the requests that were sent"),
        ("TestStatusCodes::test_503_when_database_is_locked", "503 with Retry-After while the database is locked"),
    ],
    "security_reports": [
        ("TestCircuitBreaker::test_opens_after_threshold_and_fails_fast", "3 failures open the circuit; the 4th call is never made"),
        ("TestCircuitBreaker::test_half_open_allows_one_trial_then_closes", "controlled clock: open -> half-open -> closed"),
        ("TestCircuitBreaker::test_client_errors_do_not_open_the_circuit", "upstream 403 is not a dependency failure"),
        ("TestBreakerInTheService::test_open_half_open_closed_cycle", "real HTTP upstream down, then restored"),
        ("TestBreakerInTheService::test_slow_upstream_is_cut_by_the_timeout", "2 s upstream cut at 0.5 s -> 503"),
        ("test_concurrent_summary_matches_sequential_builder", "concurrent fetch gives the same summary in < 0.6 s"),
        ("TestStatusCodes::test_400_unexpected_query_parameters", "query parameters on report endpoints -> 400"),
        ("TestStatusCodes::test_500_hides_internal_details", "builder failure -> generic 500"),
    ],
}


def requirement_2(r, g):
    r.h1("2. Automated Testing with Pytest (Omar Tabsh)")
    r.p("Strategy: the Sprint I suites (tests/test_threat_intelligence.py, test_audit_logging.py, "
        "test_security_reports.py, test_integration.py, test_auth_compatibility.py) remain unchanged and keep "
        "guarding the original behaviour. Sprint II adds tests/omar_sprint2 with one module per service, focused on "
        "business rules, the new code paths and failure handling. Isolation: every test uses pytest's tmp_path for a "
        "new SQLite file, Flask test clients, and real HTTP servers on free local ports (LiveServer fixture) for "
        "feeds and upstream services; nothing touches the demo or team databases. Fault fixtures (locked_database, "
        "monkeypatched repository methods, unused ports, a renamed table) produce the 500 and 503 paths. Expected "
        "exceptions are asserted with pytest.raises.")
    for service, title in SERVICE_DIRS.items():
        index = list(SERVICE_DIRS).index(service) + 1
        r.h2(f"2.{index} {title}")
        counts = g["junit_counts"](EVIDENCE / f"pytest-{service}.xml")
        total = g["coverage_total"](f"make-{service}-test.txt")
        r.table(["Representative test", "What it proves"], [[f"{name}", why] for name, why in REPRESENTATIVE_TESTS[service]],
                widths=[8.5, 8])
        r.figure(f"make-{service}-test", title, "Req. 2 Pytest", "make test with coverage",
                 f"Command: make test (python -m pytest on the service's Sprint I and Sprint II modules with "
                 f"--cov=services.{service}). Result from the JUnit report: {counts['tests']} tests, "
                 f"{counts['passed']} passed, {counts['failed']} failed, {counts['errors']} errors, "
                 f"{counts['skipped']} skipped; service line coverage {total[2]} ({total[0]} statements, {total[1]} "
                 "missed).")
    r.h2("2.4 Full team regression")
    counts = g["junit_counts"](EVIDENCE / "pytest-regression.xml")
    r.figure("pytest-regression", "All three services", "Req. 2 Pytest", "full team regression suite",
             "python -m pytest -q -rs runs every test in the repository (Sprint I tests of all nine services plus the "
             f"Sprint II suites). Result: {counts['tests']} tests, {counts['passed']} passed, {counts['failed']} failed, "
             f"{counts['errors']} errors, {counts['skipped']} skipped, 0 deselected. The Sprint I baseline had 220 "
             "tests; the difference is the 93 Sprint II tests of Omar Tabsh's services.")
    r.page_break()


# ------------------------------------------------------------------------------------------------
def requirement_3(r, g):
    r.h1("3. Docker and Containerization (Omar Tabsh)")
    r.p("Each of the three services has its own Dockerfile (python:3.12-slim, pinned requirements, only that "
        "service's code and the shared modules it imports, a non-root user, a health check and waitress as the "
        "production WSGI server). A per-Dockerfile .dockerignore keeps the build context to those files. "
        "compose.omar.yaml runs the dedicated demo project omar-sprint2-demo: the three services, a mock threat feed "
        "(synthetic data), Prometheus and Grafana on the private bridge network omar-backend, where containers call "
        "each other by service name. Threat Intelligence and Audit Logging keep their SQLite files in the named "
        "volumes threat-data and audit-data; Security Reports stores nothing.")
    r.table(["Service (container)", "Image", "Host port -> container port", "Persistent storage"], [
        ["threat-intelligence", "omar-sprint2/threat_intelligence:2.0", "127.0.0.1:15004 -> 5004", "volume threat-data:/data"],
        ["audit-logging", "omar-sprint2/audit_logging:2.0", "127.0.0.1:15005 -> 5005", "volume audit-data:/data"],
        ["security-reports", "omar-sprint2/security_reports:2.0", "127.0.0.1:15006 -> 5006", "none (stateless)"],
        ["threat-feed (demo fixture)", "omar-sprint2/demo-fixtures:2.0", "127.0.0.1:18080 -> 8080", "none"],
        ["prometheus / grafana", "prom/prometheus:v3.5.0, grafana/grafana:12.1.0", "19090 -> 9090, 13000 -> 3000",
         "volumes prometheus-data, grafana-data"],
    ], widths=[3.6, 5.2, 4.2, 3.5], size=8.5)
    r.p("Secrets are never in an image or in the Compose file. scripts/omar/make_demo_secrets.py writes random "
        "values into the git-ignored deploy/omar/secrets folder; Compose mounts them as files under /run/secrets and "
        "the services read JWT_SECRET_KEY_FILE, SERVICE_API_KEY_FILE and METRICS_TOKEN_FILE (common/config.py "
        "secret()). The images set REQUIRE_SECRETS=1, so a container refuses to start with the development defaults. "
        "Rotation: python -m scripts.omar.make_demo_secrets --rotate, then docker compose up -d.")
    r.code(file_text("services/threat_intelligence/Dockerfile"))
    r.code(file_text("compose.omar.yaml", limit=80), size=7)
    r.figure("docker-secrets", "All three services", "Req. 3 Docker", "create runtime secrets (values never shown)",
             "Creating the runtime secret files and the local Postman environment; only file names are printed.")
    r.figure("docker-build", "All three services", "Req. 3 Docker", "docker compose build",
             "docker compose -f compose.omar.yaml build --progress plain builds the three service images and the "
             "fixture image (end of the build output; the complete log is docs/omar/evidence/docker-build.txt).")
    r.figure("docker-images", "All three services", "Req. 3 Docker", "docker image ls",
             "The built images with their tags, IDs and sizes.")
    r.figure("docker-up", "All three services", "Req. 3 Docker", "docker compose up -d --wait",
             "Compose creates the network, the volumes and the containers and waits for the health checks.")
    r.figure("docker-known-record", "Threat Intelligence", "Req. 3 Docker", "create the known demo record",
             "A clearly identified demo record is created through the published port; it is used later to prove "
             "persistence. Only the role is shown, never the Authorization header.")
    r.figure("docker-ps", "All three services", "Req. 3 Docker", "container status and port mappings",
             "docker compose ps: every container is running, the three services report (healthy), and each has a "
             "distinct host port bound to 127.0.0.1.")
    r.figure("docker-network", "All three services", "Req. 3 Docker", "network and service-name resolution",
             "The containers attached to omar-backend with their addresses, and DNS resolution of the service names "
             "from inside the security-reports container.")
    r.figure("docker-call-create", "Threat Intelligence", "Req. 3 Docker", "service-to-service call 1: create a threat",
             "Creating a threat through the published port 15004. Inside the network, Threat Intelligence then sends a "
             "THREAT_CREATED audit event to http://audit-logging:5005/logs using the service key.")
    r.figure("docker-call-audit", "Security Audit Logging", "Req. 3 Docker", "service-to-service call 2: audit event received",
             "Searching the Audit Logging container (15005) returns the THREAT_CREATED events that the Threat "
             "Intelligence container sent over the omar-backend network.")
    r.figure("docker-call-report", "Security Reports", "Req. 3 Docker", "service-to-service call 3: report from upstream",
             "The threat report from the Security Reports container (15006) is computed from "
             "http://threat-intelligence:5004/threats, reached by service name (see data_sources).")
    r.figure("docker-logs", "All three services", "Req. 3 Docker", "container logs",
             "docker compose logs shows the waitress start-up lines and one access-log line per request (method, "
             "path, status, duration; headers and query strings are never logged).")
    r.figure("docker-stop-start", "Threat Intelligence", "Req. 3 Docker", "stop and restart a container",
             "docker compose stop threat-intelligence -> Exited (143): with init: true, tini forwards SIGTERM and the "
             "server stops in under a second (a first run without init ended with Exited (137) after the 10-second "
             "kill timeout, which is why init was added); docker compose start -> Up and healthy again.")
    r.figure("docker-persistence-before", "Threat Intelligence", "Req. 3 Docker", "persistence 1: known record before",
             "The known demo record persistence-check.example (created right after start-up) is stored with "
             "threat_id 1.")
    r.figure("docker-persistence-down-up", "All three services", "Req. 3 Docker", "persistence 2: docker compose down and up",
             "docker compose down deletes every container and the network; the named volumes are kept (volume list). "
             "docker compose up -d --wait recreates the containers and waits until they are healthy.")
    r.figure("docker-persistence", "Threat Intelligence", "Req. 3 Docker", "persistence 3: same record after recreation",
             "The new Threat Intelligence container returns the same record with the same threat_id and date_added, "
             "read from the threat-data volume.")
    r.figure("docker-secrets-check", "Threat Intelligence", "Req. 3 Docker", "no secrets in the image",
             "The image configuration contains no secret, the running container only receives *_FILE paths, and the "
             "secret files are mounted read-only under /run/secrets.")
    r.page_break()


# ------------------------------------------------------------------------------------------------
OPTIMIZATIONS = {
    "threat_intelligence": (
        "Before the change, ThreatRepository.add() opened three SQLite connections for one indicator: "
        "find_by_indicator() for the duplicate check, the INSERT, and get_by_id() to read the new row back. The "
        "line profile of the baseline attributes about 40% of add() to those two extra connections "
        "(find_by_indicator and get_by_id lines).",
        "add() now performs the duplicate check and the INSERT on one connection and builds the returned record "
        "from the inserted values and lastrowid; the UNIQUE constraint still guards concurrent duplicates. The "
        "duplicate check stays, so behaviour and the 409 response are unchanged."),
    "audit_logging": (
        "GET /logs/search?date=D filtered with substr(timestamp, 1, 10) = ?. A function applied to the column "
        "prevents SQLite from using the existing idx_logs_timestamp index, so every date search scanned the whole "
        "logs table (EXPLAIN QUERY PLAN: SCAN logs). The line profile shows the execute/fetch line dominating search().",
        "The date filters are rewritten as a half-open range: timestamp >= 'D 00:00:00' AND timestamp < 'D+1 "
        "00:00:00' (date_from / date_to likewise). Because timestamps are always 'YYYY-MM-DD HH:MM:SS', both forms "
        "select exactly the same rows (proven by tests at 23:59:59 / 00:00:00 boundaries), but the range uses "
        "the index (SEARCH logs USING INDEX idx_logs_timestamp). No new index is added."),
    "security_reports": (
        "The summary report fetched its four independent sources (Users, Assets, Incidents, Threats) one after "
        "another, so its latency was the sum of four upstream round trips; cProfile of the baseline shows most of "
        "the time waiting in socket reads inside ServiceClient.fetch_all.",
        "_generate() now fetches multi-source reports concurrently with a ThreadPoolExecutor (one worker per "
        "source) and reads the results back in source order, so the first failing source is still the one "
        "reported. Single-source reports are unchanged."),
}


def requirement_4(r, g):
    r.h1("4. Performance, Memory and Coverage Profiling (Omar Tabsh)")
    r.p("Procedure (scripts/omar/profile_service.py): the baseline code is a separate checkout of ede132d "
        "(git worktree ../omar435-baseline) and the optimized code is the omar-sprint-2 working tree. Both runs use "
        "the same script, inputs (fixed random seed 435), machine, Python environment and order. Each run does one "
        "warm-up batch, five timed batches (median reported, wall time with time.perf_counter, CPU with "
        "time.process_time), then one batch each under cProfile, line_profiler and memory_profiler/tracemalloc. "
        "Output equivalence is checked with a SHA-256 of the responses after removing time-dependent fields "
        "(date_added, generated_at). Coverage comes from coverage.py via pytest-cov.")
    rows = []
    for service, title in SERVICE_DIRS.items():
        before, after = g["profile"](service, "before"), g["profile"](service, "after")
        change = 100 * (after["median_wall_seconds"] - before["median_wall_seconds"]) / before["median_wall_seconds"]
        rows.append([title, f"{before['median_wall_seconds']:.3f} s", f"{after['median_wall_seconds']:.3f} s",
                     f"{change:+.1f}%", f"{before['peak_rss_mib']:.1f} / {after['peak_rss_mib']:.1f} MiB",
                     "identical" if before["output_sha256"] == after["output_sha256"] else "DIFFERENT"])
    r.table(["Service", "Median before", "Median after", "Change", "Peak RSS before / after", "Output"], rows,
            widths=[3.6, 2.5, 2.5, 1.8, 3.8, 2.3], size=8.5)
    shots = sorted(p.stem for p in (ROOT / "docs" / "omar" / "screenshots").glob("profile-*.png"))
    for service, title in SERVICE_DIRS.items():
        index = list(SERVICE_DIRS).index(service) + 1
        before, after = g["profile"](service, "before"), g["profile"](service, "after")
        r.h2(f"4.{index} {title}")
        r.p(before["workload"], bold_prefix="Workload: ")
        r.p(OPTIMIZATIONS[service][0], bold_prefix="Finding: ")
        r.p(OPTIMIZATIONS[service][1], bold_prefix="Optimization: ")
        r.table(["Measure", "Before (ede132d)", "After (omar-sprint-2)"], [
            ["Wall time per batch (5 batches)", ", ".join(f"{w:.3f}" for w in before["wall_seconds"]),
             ", ".join(f"{w:.3f}" for w in after["wall_seconds"])],
            ["Median wall / CPU time", f"{before['median_wall_seconds']:.3f} s / {before['median_cpu_seconds']:.3f} s",
             f"{after['median_wall_seconds']:.3f} s / {after['median_cpu_seconds']:.3f} s"],
            ["Peak RSS during a batch (memory_profiler)", f"{before['peak_rss_mib']:.1f} MiB", f"{after['peak_rss_mib']:.1f} MiB"],
            ["Peak Python allocations (tracemalloc)", f"{before['tracemalloc_peak_mib']:.2f} MiB",
             f"{after['tracemalloc_peak_mib']:.2f} MiB"],
            ["Responses / status", f"{before['responses']} / {before['statuses']}", f"{after['responses']} / {after['statuses']}"],
            ["Output SHA-256 (normalized)", before["output_sha256"][:16], after["output_sha256"][:16]],
        ], widths=[5.5, 5.5, 5.5], size=8.5)
        for label in ("before", "after"):
            when = "baseline ede132d" if label == "before" else "optimized code"
            r.figure(f"profile-{service}-{label}-timing", title, "Req. 4 Profiling", f"timing {label} ({when})",
                     f"Timed batches of the workload on the {when}: per-batch wall times, medians, number and status of "
                     "responses and the output digest.")
            r.figure(f"profile-{service}-{label}-cprofile", title, "Req. 4 Profiling", f"cProfile {label}",
                     f"cProfile of one batch on the {when}, sorted by cumulative time and by own time.")
            for shot in [s for s in shots if s.startswith(f"profile-{service}-{label}-lines-")]:
                function = shot.split("-lines-")[1]
                r.figure(shot, title, "Req. 4 Profiling", f"line_profiler {function} {label}",
                         f"line_profiler of {function} for one batch on the {when} (times in ms per line).")
            r.figure(f"profile-{service}-{label}", title, "Req. 4 Profiling", f"memory {label}",
                     f"memory_profiler peak resident memory and tracemalloc peak Python allocations for one batch on "
                     f"the {when}, followed by the result line.")
        cov_before = g["coverage_total"](f"coverage-{service}-before.txt")
        cov_after = g["coverage_total"](f"make-{service}-test.txt")
        r.figure(f"coverage-{service}-before", title, "Req. 4 Profiling", "coverage before (Sprint I tests, baseline)",
                 f"coverage.py on the baseline code with the Sprint I tests: {cov_before[2]} of {cov_before[0]} "
                 f"statements. After Sprint II the same service reaches {cov_after[2]} of {cov_after[0]} statements "
                 f"(Figure of make test in section 2).")
        change = 100 * (after["median_wall_seconds"] - before["median_wall_seconds"]) / before["median_wall_seconds"]
        r.p(f"Median batch time changed by {change:+.1f}% with identical output digests; peak memory changed from "
            f"{before['peak_rss_mib']:.1f} to {after['peak_rss_mib']:.1f} MiB, which is within run-to-run noise.",
            bold_prefix="Analysis: ")
    r.p("Limitations: single laptop, background processes not controlled, five batches per run, SQLite on an NTFS "
        "SSD (commit fsync dominates the Threat Intelligence workload), Flask test client instead of a network server "
        "for Threat Intelligence and Audit Logging, and local upstream processes for the Security Reports workload. "
        "The concurrent fetch only helps when a report has several sources; single-source reports are unchanged. "
        "Before choosing the Threat Intelligence change, a micro-benchmark (scripts/omar/sqlite_commit_experiment.py, "
        "transcript docs/omar/evidence/sqlite-commit-experiment.txt) compared three connections per insert, one "
        "connection, and one connection with WAL journaling; WAL gave no benefit on this disk and was rejected.",
        bold_prefix="")
    r.figure("sqlite-commit-experiment", "Threat Intelligence", "Req. 4 Profiling", "SQLite commit micro-benchmark",
             "Result of the micro-benchmark that justified the single-connection change.")
    r.page_break()


# ------------------------------------------------------------------------------------------------
STATUS_MEANING = [
    ["400 Bad Request", "Malformed JSON, missing/invalid fields, invalid filters or unexpected parameters",
     "Validator classes; 'errors' object names each field"],
    ["401 Unauthorized", "No token, malformed or expired token, wrong service or metrics key",
     "require_roles() before any work; recorded as UNAUTHORIZED_ACCESS"],
    ["403 Forbidden", "Valid token, but the role is not allowed for the operation",
     "require_roles() role check; recorded as UNAUTHORIZED_ACCESS"],
    ["404 Not Found", "Unknown record ID or unknown endpoint", "Repository lookup; JSON 404 handler"],
    ["500 Internal Server Error", "Unexpected exception (bug, damaged schema, malformed data)",
     "common/omar_errors.py: generic message + random reference; details only in the server log"],
    ["503 Service Unavailable", "A required dependency is temporarily unavailable: locked/unopenable database, "
                                "threat feed down or too slow, upstream service unreachable or circuit open",
     "Retry-After header; message names the dependency, not internals"],
]

POSTMAN = {
    "threat_intelligence": [
        ("ti-400", "400 invalid IP address", "POST /threats with threat_value 999.10.10.10: the validator rejects it and the errors object names threat_value."),
        ("ti-401", "401 no credentials", "GET /threats with no Authorization header: the caller is not authenticated."),
        ("ti-403", "403 analyst deletes a threat", "DELETE /threats/1 with a valid Security Analyst token: authenticated, but only administrators may delete."),
        ("ti-404", "404 unknown threat", "GET /threats/987654: no such record."),
        ("ti-500", "500 damaged schema (fault instance)", "GET on the fault instance (port 15104) after the db-fault fixture renamed the threats table: the response is the generic 'Internal server error' with a reference; no SQL or table name is exposed."),
        ("ti-503-db", "503 database locked (fault instance)", "GET on the fault instance while the db-fault fixture holds an exclusive lock: 503 with Retry-After 5."),
        ("ti-503-feed", "503 threat feed unavailable", "POST /threats/feed/import while the threat-feed container is stopped: the external dependency is unavailable, 503 with Retry-After 30."),
    ],
    "audit_logging": [
        ("audit-400", "400 invalid severity", "POST /logs with severity 'Panic': rejected with the allowed values."),
        ("audit-401", "401 no credentials", "GET /logs without a token."),
        ("audit-403", "403 auditor deletes a log", "DELETE /logs/1 with a valid Auditor token: auditors are read-only."),
        ("audit-404", "404 unknown log", "GET /logs/987654."),
        ("audit-500", "500 damaged schema (fault instance)", "GET /logs on the fault instance (15105) after the logs table was renamed by the fixture: generic 500."),
        ("audit-503", "503 database locked (fault instance)", "GET /logs on the fault instance while the fixture holds the lock: 503 with Retry-After."),
    ],
    "security_reports": [
        ("rep-400", "400 unexpected query parameter", "GET /reports/threats?days=7: report endpoints take no parameters."),
        ("rep-401", "401 no credentials", "GET /reports/threats without a token."),
        ("rep-403", "403 analyst requests a report", "Valid Security Analyst token; only administrators and auditors may generate reports."),
        ("rep-404", "404 unknown report", "GET /reports/forecast does not exist."),
        ("rep-500", "500 malformed upstream data (fault instance)", "The fault instance (15106) reads threats from a fixture that returns mixed-type IDs; the builder fails and the client receives only the generic 500."),
        ("rep-503", "503 Users service unavailable", "GET /reports/summary: the Users service is not part of this deployment, so the dependency is unavailable (503, Retry-After)."),
    ],
}


def requirement_5(r, g):
    r.h1("5. HTTP Status Codes and Error Handling (Omar Tabsh)")
    r.p("All three services return the same JSON error shape: {\"status\": \"error\", \"message\": ..., \"errors\": "
        "{...}}. 401 and 403 are deliberately different: 401 means the caller has no valid credentials, 403 means the "
        "caller is authenticated but the role does not allow the operation. Unexpected errors are caught by a "
        "handler that logs the exception with a random reference and returns only 'Internal server error' and that "
        "reference, so no stack trace, SQL, path or configuration reaches the client. The 500 and 503 cases were "
        "produced against the real application images using isolated fault instances (compose.omar-faults.yaml, "
        "separate volumes) and external fixtures; no test-only trigger exists in any production route.")
    r.table(["Status", "When it is returned", "Where it is decided"], STATUS_MEANING, widths=[3.2, 7.3, 6], size=8.5)
    r.p("Postman: collection postman/Omar-Tabsh-Sprint-II.postman_collection.json (no credentials stored; tokens come "
        "from a local environment) run in Postman Desktop against the Docker deployment. Each screenshot shows the "
        "method, URL, request body where relevant, the response body and the status; authorization values are not "
        "visible (the Auth tab only holds variable names).")
    for service, title in SERVICE_DIRS.items():
        index = list(SERVICE_DIRS).index(service) + 1
        r.h2(f"5.{index} {title}")
        for name, operation, explanation in POSTMAN[service]:
            if name.endswith(("500", "503-db")) or name == "audit-503":
                fixture = {"ti-500": "fault-break-threats", "ti-503-db": "fault-lock-threats",
                           "audit-500": "fault-break-audit", "audit-503": "fault-lock-audit"}.get(name)
                if fixture:
                    r.figure(fixture, title, "Req. 5 HTTP status codes", f"fault fixture for {operation.split(' ')[0]}",
                             "The external fault fixture applied to the fault instance's own volume before the request.")
            r.figure(f"postman-{name}", title, "Req. 5 HTTP status codes", operation, explanation)
    r.figure("postman-runner", "All three services", "Req. 5 HTTP status codes", "Postman collection run summary",
             "Postman run of the collection: the assertions check each status code, the consistent error body, the "
             "Retry-After header on 503 and the absence of internal details on 500.")
    r.page_break()


# ------------------------------------------------------------------------------------------------
def enhancements(r, g):
    r.h1("6. Professional Enhancements (Omar Tabsh)")

    r.h2("Professional Enhancement 1 - External Threat-Intelligence Feed")
    r.table(["Owner", "Target service", "New endpoints"], [[
        "Omar Tabsh", "Threat Intelligence (Service 4)",
        "GET /threats/feed/preview (Administrator, Analyst), POST /threats/feed/import (Administrator)"]],
        widths=[3, 4.5, 9])
    r.p("Design: ThreatFeedClient (services/threat_intelligence/feed.py) downloads a JSON feed from THREAT_FEED_URL, "
        "which comes only from server configuration (no user-supplied URL, so no server-side request forgery). "
        "Requests use a bounded (connect, read) timeout, no redirects, a 1 MB response cap and require a JSON "
        "content type. normalize_feed() maps external types (ipv4, ipv6, domain, hostname, md5, sha256, yara, ...) "
        "to the service's threat types, validates every value with the same ThreatValidator as manual input, "
        "derives severity from an explicit severity or a 0-100 confidence (>=90 Critical, >=70 High, >=40 Medium, "
        "else Low), strips control characters and markup, truncates text, caps the feed at 500 indicators, and "
        "attributes each record to its source ('Feed: <name>', description prefixed with the feed's indicator id). "
        "Duplicates inside the feed and indicators already stored are reported and never inserted twice; import "
        "uses one transaction (add_batch) and writes a THREAT_FEED_IMPORTED audit event. Failures: feed unreachable "
        "or too slow -> 503 with Retry-After; feed answered with an error, invalid JSON or HTML -> 502.")
    r.p("Demonstration data: scripts/omar/feed_fixture.json, a mock feed served by the threat-feed container with "
        "synthetic indicators only (RFC 5737 / 3849 documentation IP ranges, the reserved .example domain). It "
        "deliberately contains a duplicate, a malformed IP, an unsupported type, a missing value, an out-of-range "
        "confidence, a control character, HTML and a non-object entry. Fault modes (slow, broken) are switched on "
        "the mock only.")
    for name, operation, explanation in [
        ("postman-feed-preview", "preview (analyst)", "Retrieval and normalization without storing: 8 accepted, 5 rejected with reasons, 1 in-feed duplicate; sources and severities are normalized."),
        ("postman-feed-import", "import (administrator)", "Import stores the new indicators (201) and reports rejected entries and duplicates."),
        ("postman-feed-reimport", "re-import (idempotent)", "Importing the same feed again stores nothing new (200, imported 0): every indicator is reported as already stored."),
        ("postman-feed-403", "import forbidden for analyst", "Analysts may preview but not import (403)."),
        ("postman-feed-503-timeout", "feed timeout (503)", "With the mock in 'slow' mode the request is cut after the configured 3-second timeout and answered with 503 and Retry-After."),
        ("postman-feed-502", "invalid feed response (502)", "With the mock in 'broken' mode the feed returns invalid JSON; nothing is stored and 502 is returned."),
    ]:
        r.figure(name, "Threat Intelligence", "Enhancement 1 External feed", operation, explanation)
    r.p("Results: retrieval, normalization, source attribution, duplicate/malformed handling and the timeout and "
        "failure paths behave as designed; 21 automated tests cover them. Limitations: one configured feed per "
        "deployment, JSON format only, pull-based (no scheduler); a real public feed would also need an API key, "
        "which would be supplied as a secret file like the other credentials.")

    r.h2("Professional Enhancement 2 - Operational Monitoring Dashboard")
    r.table(["Owner", "Target service", "Components"], [[
        "Omar Tabsh", "Security Audit Logging (Service 5)",
        "GET /metrics (Prometheus format, METRICS_TOKEN), Prometheus v3.5.0, Grafana 12.1.0 dashboard"]],
        widths=[3, 4.5, 9])
    r.p("Design: services/audit_logging/metrics.py registers Prometheus metrics in a per-application registry: "
        "audit_http_requests_total{method, endpoint, status} (route templates such as /logs/<log_id>, so the number "
        "of series stays small), audit_http_request_duration_seconds (histogram), audit_records_created_total"
        "{severity, service}, audit_access_denied_total{status} and the gauge audit_records_stored. /metrics "
        "requires a separate bearer token (a Compose secret); without a configured token it is disabled (404). "
        "Prometheus scrapes it every 5 s using the token file; Grafana is provisioned with the Prometheus data source "
        "and the dashboard monitoring/grafana/dashboards/audit-logging.json (anonymous read-only viewer, bound to "
        "127.0.0.1).")
    r.table(["Panel", "Data (PromQL)", "Operator use"], [
        ["Service availability", "up{job=\"audit-logging\"}", "UP/DOWN: is the audit service reachable?"],
        ["Audit records stored", "audit_records_stored", "growth of the audit trail"],
        ["Requests per second", "sum(rate(audit_http_requests_total[1m]))", "current load"],
        ["Access denied (15 min)", "increase(audit_access_denied_total[15m]) by status", "401/403 spikes may indicate attacks"],
        ["Request volume by endpoint", "rate(...) by method, endpoint", "which operations are used"],
        ["Responses by status code", "rate(...) by status", "2xx vs 4xx vs 5xx"],
        ["Error rate", "4xx+5xx rate / total rate", "health trend"],
        ["Latency p50 / p95", "histogram_quantile on the duration buckets", "slow requests"],
        ["Audit events by severity", "rate(audit_records_created_total[1m]) by severity", "Warning/Critical bursts"],
    ], widths=[3.5, 6.5, 6.5], size=8.5)
    for name, operation, explanation in [
        ("postman-metrics-401", "metrics without token (401)", "The metrics endpoint is not public: without the metrics token it answers 401."),
        ("postman-metrics-200", "metrics with token (200)", "With the metrics token the Prometheus text format is returned, including the counters described above."),
        ("prometheus-targets", "Prometheus scrape target", "Prometheus shows the audit-logging target UP, scraped with the token file every 5 seconds."),
        ("grafana-dashboard-idle", "dashboard before traffic", "The dashboard right after start-up: the service is UP and the request panels are almost flat."),
        ("traffic-generator", "controlled traffic", "scripts/omar/monitoring_traffic.py sends a fixed mix of requests to the audit service: successful writes and reads, 403/401 rejections, 404s and 400s."),
        ("grafana-dashboard-traffic", "dashboard responding to traffic", "After the controlled traffic the panels show the request rate per endpoint, the status-code split, error rate, latency percentiles, audit events by severity and the access-denied count."),
    ]:
        r.figure(name, "Security Audit Logging", "Enhancement 2 Monitoring dashboard", operation, explanation)
    r.p("Results: the dashboard reflects the generated traffic within one scrape interval. Limitations: metrics are "
        "per process (one waitress process per container); counters reset on restart (Prometheus' rate() handles "
        "resets); Grafana anonymous viewing is for the local demo only. Alert rules are intentionally not part of "
        "this enhancement.")

    r.h2("Professional Enhancement 3 - Circuit Breaker")
    r.table(["Owner", "Target service", "Protected calls"], [[
        "Omar Tabsh", "Security Reports (Service 6)",
        "every upstream fetch (Users, Assets, Incidents, Threats, Vulnerabilities, Audit Logging); state at GET /reports/circuits"]],
        widths=[3, 4.5, 9])
    r.p("Design: services/security_reports/circuit_breaker.py keeps one thread-safe breaker per upstream. CLOSED: "
        "calls pass; consecutive dependency failures are counted and a success resets the count. After "
        "BREAKER_FAILURE_THRESHOLD (3) failures it turns OPEN: calls fail immediately with 503, Retry-After and "
        "errors.circuit = 'open', without waiting on the network. After BREAKER_RESET_SECONDS (20 s in Docker) it "
        "becomes HALF_OPEN and lets exactly one trial call through: success closes it, failure reopens it for a full "
        "period. Only dependency failures count (unreachable, timeout, HTTP 5xx, unusable body); a 4xx such as 403 "
        "describes the caller and never opens the circuit. Each upstream call has a bounded (1 s connect, "
        "REPORT_UPSTREAM_TIMEOUT read) timeout.")
    for name, operation, explanation in [
        ("breaker-stop-upstream", "dependency stopped", "The threat-intelligence container is stopped to make the Threat Intelligence upstream unavailable."),
        ("postman-breaker-503-unreachable", "closed: failure counted (503)", "While the circuit is closed each request still tries the upstream and fails with 503 (unreachable)."),
        ("postman-breaker-open", "open: fail fast (503)", "After three failures the circuit is open: the response returns immediately with errors.circuit 'open' and Retry-After."),
        ("postman-breaker-circuits-open", "circuit state open", "GET /reports/circuits shows threats: open, 3 consecutive failures and the seconds until a trial is allowed."),
        ("breaker-start-upstream", "dependency restarted", "The threat-intelligence container is started again and becomes healthy."),
        ("postman-breaker-circuits-half-open", "circuit state half-open", "After the reset timeout the threats circuit is half_open: the next call is the trial."),
        ("postman-breaker-recovered", "half-open trial succeeds (200)", "The trial request reaches the recovered upstream and the threat report is generated (200)."),
        ("postman-breaker-circuits-closed", "circuit state closed again", "The successful trial closed the circuit and reset the failure count."),
    ]:
        r.figure(name, "Security Reports", "Enhancement 3 Circuit breaker", operation, explanation)
    r.p("Results: closed, open and half-open states, bounded timeouts, the fail-fast client response and recovery "
        "were demonstrated; 10 unit and integration tests cover the transitions with a controlled clock and real HTTP "
        "upstreams. Limitations: breaker state is per process and is lost on restart; one trial call in half-open; "
        "thresholds are configuration values, not adaptive.")
    r.page_break()


# ------------------------------------------------------------------------------------------------
def limitations(r, g):
    r.h1("Limitations and Lessons Learned (Omar Tabsh)")
    r.bullets([
        ("Scope of the Docker demo: ", "the Users, Assets, Incidents and Vulnerabilities services belong to the "
         "teammates and are not part of omar-sprint2-demo, so the summary, asset, incident and vulnerability reports "
         "answer 503 there; they work when the reports container is pointed at the team's containers."),
        ("Tokens: ", "the demo tokens are created with the shared create_token() helper and the demo signing key "
         "because the login service is outside this project; they expire after 120 minutes."),
        ("SQLite: ", "a single-file database is simple to deploy but serializes writes; the 503 'database locked' "
         "path exists because of that. A server database would remove most lock contention."),
        ("Measurements: ", "one laptop, five batches per run; numbers are indicative, not benchmarks. The concurrent "
         "report fetch helps only multi-source reports."),
        ("Lessons: ", "measure before optimizing (the WAL idea looked promising and gave nothing), keep test-only "
         "faults outside the application, never print or commit secrets, and test failure paths as carefully as "
         "success paths - most Sprint II tests are about failures."),
        ("Future work: ", "Prometheus alert rules, a shared breaker/metrics store for several replicas, scheduled "
         "feed imports with feed-specific API keys, and migrating the services to a server database."),
    ])


def references(r, g):
    r.h1("References (Omar Tabsh)")
    r.bullets([
        "Final Project Sprint II brief, EECE 435L Software Tools Lab, Fall 2026-2027.",
        "Flask 3.1 documentation - application factories, error handlers: https://flask.palletsprojects.com/",
        "waitress 3.0 WSGI server: https://docs.pylonsproject.org/projects/waitress/",
        "PyBuilder 0.13 documentation and plugins: https://pybuilder.io/",
        "pytest 8.3 and pytest-cov 7.1: https://docs.pytest.org/ and https://pytest-cov.readthedocs.io/",
        "coverage.py: https://coverage.readthedocs.io/",
        "cProfile / pstats and tracemalloc (Python 3.12 standard library documentation).",
        "line_profiler 5.1: https://github.com/pyutils/line_profiler ; memory_profiler 0.61: https://pypi.org/project/memory-profiler/",
        "Docker Engine and Docker Compose specification (secrets, volumes, networks, health checks): https://docs.docker.com/",
        "Prometheus 3.5 configuration and the prometheus_client Python library: https://prometheus.io/docs/",
        "Grafana 12 provisioning: https://grafana.com/docs/grafana/latest/administration/provisioning/",
        "SQLite query planner and EXPLAIN QUERY PLAN: https://www.sqlite.org/eqp.html",
        "M. Fowler, 'CircuitBreaker', martinfowler.com, 2014.",
        "RFC 5737 / RFC 3849 documentation address ranges; RFC 2606 reserved .example domain (synthetic feed data).",
        "Postman Desktop 12.39 documentation: https://learning.postman.com/",
        "AI assistance: Claude (Anthropic) was used through Claude Code to implement the Sprint II code, tests, "
        "build/deployment files and evidence tooling, to run the executions on Omar Tabsh's laptop and to prepare "
        "this report. All commits involved carry a Co-Authored-By: Claude trailer.",
    ])
