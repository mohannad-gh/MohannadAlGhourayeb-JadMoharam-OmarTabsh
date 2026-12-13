# Build Omar Tabsh's presenter guide (what to say in the 5-minute demo, what was done and why it helps)
# Omar Tabsh - 202400798
#
#   python -m scripts.omar.report.build_presenter_guide
#
# Output: docs/omar/presentation/Omar-Tabsh-Presenter-Guide.docx

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "docs" / "omar" / "presentation" / "Omar-Tabsh-Presenter-Guide.docx"

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
BLUE = RGBColor(0x2E, 0x75, 0xB6)
GREY = RGBColor(0x40, 0x40, 0x40)
FONT = "Calibri"

doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Inches(8.5), Inches(11)
for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(section, side, Inches(0.9))

normal = doc.styles["Normal"]
normal.font.name = FONT
normal.font.size = Pt(11)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.1
for name, size, color, before, after in (("Title", 26, NAVY, 0, 4), ("Heading 1", 18, NAVY, 18, 8),
                                         ("Heading 2", 13.5, BLUE, 14, 4), ("Heading 3", 11.5, NAVY, 10, 2)):
    style = doc.styles[name]
    style.font.name = FONT
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = color
    rfonts = style.element.rPr.find(qn("w:rFonts"))
    if rfonts is not None:
        for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            rfonts.attrib.pop(qn(attr), None)
        rfonts.set(qn("w:ascii"), FONT)
        rfonts.set(qn("w:hAnsi"), FONT)
    style.paragraph_format.space_before = Pt(before)
    style.paragraph_format.space_after = Pt(after)
    style.paragraph_format.keep_with_next = True


def shade(paragraph, fill, border=None):
    p_pr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    if border:
        borders = OxmlElement("w:pBdr")
        left = OxmlElement("w:left")
        left.set(qn("w:val"), "single")
        left.set(qn("w:sz"), "24")
        left.set(qn("w:space"), "8")
        left.set(qn("w:color"), border)
        borders.append(left)
        p_pr.append(borders)
    p_pr.append(shd)


def runs(paragraph, text, size=None, color=None, italic=False):
    """Add text where **bold** segments are bold."""
    for index, part in enumerate(text.split("**")):
        if not part:
            continue
        run = paragraph.add_run(part)
        run.bold = index % 2 == 1
        run.italic = italic
        if size:
            run.font.size = Pt(size)
        if color:
            run.font.color.rgb = color
    return paragraph


def para(text, **kwargs):
    return runs(doc.add_paragraph(), text, **kwargs)


def bullets(items, style="List Bullet"):
    for item in items:
        paragraph = runs(doc.add_paragraph(style=style), item)
        paragraph.paragraph_format.space_after = Pt(3)


def say(text):
    """A shaded 'say this' box."""
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Inches(0.15)
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(8)
    paragraph.paragraph_format.keep_together = True
    shade(paragraph, "EEF3F9", border="2E75B6")
    label = paragraph.add_run("Say:  ")
    label.bold = True
    label.font.color.rgb = BLUE
    runs(paragraph, f"“{text}”", italic=True)


def labelled(label, text):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(3)
    paragraph.paragraph_format.keep_with_next = True
    run = paragraph.add_run(f"{label}  ")
    run.bold = True
    run.font.color.rgb = NAVY
    runs(paragraph, text)


def step(title, time, do=None, expect=None, line=None, tip=None):
    doc.add_heading(f"{time}   {title}", level=3)
    if do:
        labelled("Do:", do)
    if line:
        say(line)
    if expect:
        labelled("You should see:", expect)
    if tip:
        labelled("Tip:", tip)


def table(rows, widths, header=True):
    grid = doc.add_table(rows=len(rows), cols=len(widths))
    grid.style = "Table Grid"
    grid.alignment = WD_TABLE_ALIGNMENT.CENTER
    for r, row in enumerate(rows):
        tr_pr = grid.rows[r]._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:cantSplit"))
        for c, value in enumerate(row):
            cell = grid.cell(r, c)
            cell.width = Inches(widths[c])
            cell.paragraphs[0].paragraph_format.space_after = Pt(2)
            runs(cell.paragraphs[0], value, size=10)
            if header and r == 0:
                for run in cell.paragraphs[0].runs:
                    run.bold = True
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                tc_pr = cell._tc.get_or_add_tcPr()
                shd = OxmlElement("w:shd")
                shd.set(qn("w:val"), "clear")
                shd.set(qn("w:color"), "auto")
                shd.set(qn("w:fill"), "1F3A5F")
                tc_pr.append(shd)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def benefit(what, how, why):
    labelled("What I did:", what)
    if how:
        bullets(how)
    labelled("Why it was beneficial:", "")
    bullets(why)


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# Title ------------------------------------------------------------------------------------------
doc.add_paragraph("Presenter Guide - Sprint I and Sprint II Demo", style="Title")
para("Omar Tabsh (202400798)  |  EECE 435L Software Tools Lab  |  Security Incident Detection and Response System",
     color=GREY)
para("My services: **Threat Intelligence** (Service 4), **Security Audit Logging** (Service 5) and "
     "**Security Reports** (Service 6). Branch: **omar-sprint-2**.", color=GREY)
para("How to use this guide: Part 1 is the exact 5-minute talk, with what to click and what should "
     "appear. Part 2 explains what I did in each area and why it helps, so I can answer “why” "
     "questions. Part 3 is my prepared answer if the professor asks about tests. Parts 4 and 5 cover "
     "other likely questions and what to do if something goes wrong.")

table([
    ["Part", "Time", "What happens"],
    ["Slides 1 to 5", "0:00 - 2:30", "Who I am, Sprint I, Sprint II requirements, profiling, enhancements"],
    ["Live demo", "2:30 - 4:45", "Docker, Postman status codes, threat feed, Grafana, circuit breaker"],
    ["Close", "4:45 - 5:00", "Where everything is on GitHub, then questions"],
], [1.4, 1.2, 4.1])

# Part 1 -----------------------------------------------------------------------------------------
doc.add_heading("Part 1 - What to say (5 minutes)", level=1)
doc.add_heading("Slides (about 2 minutes 30 seconds)", level=2)
step("Slide 1 - Title", "0:00", do="Start PowerPoint in slideshow mode (F5).",
     line="Hi, I'm Omar Tabsh. In our Security Incident Detection and Response System I own three services: "
          "Threat Intelligence, Security Audit Logging and Security Reports. I'll show what I built in "
          "Sprint I, what I added in Sprint II, and then demo it live.")
step("Slide 2 - Sprint I", "0:20",
     line="In Sprint I I built 18 APIs across these three services with Flask, SQLite and JWT role checks. "
          "Threat Intelligence stores indicators such as IPs, domains and file hashes. It validates their "
          "format and rejects duplicates with a 409. Audit Logging is append-only: there is no update route "
          "and a database trigger blocks any change, so logs cannot be tampered with, and even deleting a log "
          "writes a LOG_DELETED record. Security Reports stores nothing. It builds every report live from the "
          "other services' APIs using the caller's own token. I also wrote the shared common package that all "
          "nine services use for JWT checks, roles, audit events and one JSON error format.",
     tip="Point at each card and say one sentence. Don't read the cards aloud.")
step("Slide 3 - Sprint II requirements", "1:00",
     line="For Sprint II I applied all six requirements to my three services on my branch omar-sprint-2. "
          "PyBuilder and a Makefile build each service. I added 93 pytest test cases, and the whole team suite, "
          "313 tests, passes. Each service runs in its own non-root Docker container. I profiled and "
          "optimized each one, every status code is demonstrated in Postman, and I added one enhancement "
          "per service.")
step("Slide 4 - Profiling", "1:30",
     line="I measured before changing anything, and each service had a different bottleneck. Threat "
          "Intelligence opened three database connections per insert, so I made it one: 26 percent faster. "
          "Audit Logging's date search scanned the whole table, and rewriting it as a range lets SQLite use "
          "the index: 72 percent faster. Reports fetched its four sources one after another, and now it "
          "fetches them in parallel: 57 percent faster. The output is identical before and after, which I "
          "checked with a SHA-256 hash.",
     tip="Point at the Audit Logging bars. That is the biggest drop.")
step("Slide 5 - Enhancements", "2:00",
     line="The three enhancements are an external threat feed that imports and normalizes indicators, a "
          "monitoring dashboard where Audit Logging exposes Prometheus metrics and Grafana graphs them, and "
          "a circuit breaker in Reports so that a dead dependency fails fast instead of making users wait. "
          "Let me show them live.",
     do="Press Esc. Skip slide 6, which is a backup.")

doc.add_heading("Live demo (about 2 minutes 15 seconds)", level=2)
step("Docker", "2:30", do="Alt+Tab to Docker Desktop, open Containers, then the omar-sprint2-demo project.",
     line="Everything runs with Docker Compose: my three services, the mock threat feed, Prometheus and "
          "Grafana. The health checks are green. Data is stored in named volumes, so it survives a restart, "
          "and secrets are mounted as files at runtime. They are never inside the image or in Git.",
     expect="Six containers running. The three services show healthy.")
step("Postman - status codes", "2:50",
     do="In Postman open the folder “Threat Intelligence (Service 4)” and send these four requests "
        "in order.",
     tip="If the first click only focuses Postman, click Send again.")
table([
    ["Request", "Expected", "Say"],
    ["TI - 400 invalid IP address", "400 Bad Request", "Input is validated before anything is stored."],
    ["TI - 401 no credentials", "401 Unauthorized", "No token, so we don't know who you are."],
    ["TI - 403 analyst deletes a threat", "403 Forbidden", "Valid token, but the analyst role can't delete."],
    ["TI - 404 unknown threat", "404 Not Found", "The record doesn't exist."],
], [2.4, 1.3, 3.0])
say("The 500 and 503 cases are in the collection too. A 500 never shows the stack trace or SQL, only a "
    "reference number that matches the server log.")
step("Threat feed (Enhancement 1)", "3:30", do="Folder “Enhancement 1”, request “Feed - 200 "
                                               "preview (analyst)”, Send.",
     line="Preview shows what an import would do: which indicators are accepted, which are rejected as "
          "malformed and which are duplicates. Nothing is stored. Only an admin can actually import, and "
          "importing again adds nothing because duplicates are skipped.",
     expect="200 OK with a summary of accepted, rejected and duplicates.")
step("Grafana (Enhancement 2)", "3:50", do="Alt+Tab to Chrome, Grafana tab.",
     line="The requests I just sent appear here: request rate, latency, error rate, and the 401s and 403s in "
          "the access-denied panel. Prometheus scrapes the service every 5 seconds.",
     tip="If the panels haven't moved yet, keep talking for 5 seconds.")
step("Circuit breaker (Enhancement 3)", "4:05",
     do="Double-click demo-1-stop-threat-intelligence.cmd. In Postman open “Enhancement 3” and send "
        "“Breaker - 503 upstream unreachable” three times, then a fourth time.",
     line="I've stopped Threat Intelligence. Each request now counts a failure. After three failures the "
          "circuit opens, and Reports doesn't even try any more. It answers immediately with a 503 and a "
          "Retry-After instead of making every user wait for a timeout.",
     expect="Three times 503 “not reachable”, then 503 “circuit open, failing fast” "
            "with a Retry-After header.")
labelled("Then:", "Double-click demo-2-start-threat-intelligence.cmd, wait about 20 seconds, and send "
                  "“Breaker - 200 recovered report”.")
say("After a 20-second cooldown the breaker lets one trial request through. It succeeds, so the circuit "
    "closes again by itself. No one had to restart Reports.")
labelled("If short on time:", "Stop after the “circuit open” response, say that it recovers on its "
                               "own, and restart Threat Intelligence after the demo.")
step("Close", "4:45",
     line="All the code, tests, Dockerfiles, the Postman collection and the profiling evidence are on GitHub "
          "on the omar-sprint-2 branch. Thank you. I'm happy to take questions.")

# Part 2 -----------------------------------------------------------------------------------------
page_break()
doc.add_heading("Part 2 - What I did and why it was beneficial", level=1)
para("Use these when the professor asks “how did you do that?” or “why does that matter?”. "
     "Each section has the facts and then the benefit in one or two lines that I can say directly.")

doc.add_heading("Sprint I - the three services", level=2)
benefit("Built 18 REST APIs in Flask with SQLite, protected by JWT and role checks (admin, analyst, user, "
        "auditor), plus the shared common package used by all nine team services.",
        ["**Threat Intelligence:** add, list, get, search, update and delete indicators, with IP, domain and "
         "hash validation and duplicate rejection (409).",
         "**Audit Logging:** create, list, get, search, delete and logs-by-user. Records are immutable (no "
         "update route, plus a SQLite trigger). Other services write through a shared service key.",
         "**Security Reports:** summary, incidents, assets, threats, vulnerabilities and activity, computed "
         "live from the other services' APIs.",
         "Delivered through GitHub pull requests #1 and #3, both merged into main."],
        ["One shared auth and error format means all nine services behave the same way, and a client "
         "only has to learn one error shape.",
         "An immutable audit log is what makes it trustworthy as evidence in a security system.",
         "Reports never holds a stale copy of data, because it always asks the source of truth."])

doc.add_heading("Build automation (PyBuilder + Make)", level=2)
benefit("Each service has its own build.py (PyBuilder) and Makefile with the targets install, build, test, "
        "package, docker and clean.",
        ["PyBuilder produces a wheel, a source distribution and a deploy zip for each service.",
         "make test runs that service's Sprint I and Sprint II tests with coverage and writes a JUnit "
         "XML report.",
         "A verification script lists every file in the wheel, sdist and zip, and fails if a file the "
         "service needs at run time is missing."],
        ["One command builds the same way on every machine. There are no “it works on my "
         "laptop” steps to remember.",
         "Tests run as part of the build, so a broken change is caught before it is packaged."])

doc.add_heading("Testing (pytest)", level=2)
benefit("Added 93 pytest test cases for my three services in tests/omar_sprint2 (57 test functions, some "
        "parametrized). The whole team suite is 313 tests, and all pass.",
        ["They cover business rules, access control, boundaries and failure handling. Part 3 has the details.",
         "Coverage: Threat Intelligence 95%, Audit Logging 96%, Security Reports 96% (up from 89% before "
         "Sprint II for Reports)."],
        ["I could optimize the code with confidence: the tests prove the faster version gives exactly the "
         "same results.",
         "Failure cases that are hard to show by hand, such as a locked database or a slow feed, are checked "
         "automatically every run."])

doc.add_heading("Docker and Docker Compose", level=2)
benefit("Each service has its own Dockerfile. compose.omar.yaml runs the three services plus the mock feed, "
        "Prometheus and Grafana on one network.",
        ["Images are based on python:3.12-slim, run as a non-root user and have a HEALTHCHECK.",
         "Data lives in named volumes, so it survives docker compose down and up.",
         "Secrets (JWT key, service key, metrics token, Grafana password) are Compose secrets mounted as files. "
         "With REQUIRE_SECRETS=1, a container refuses to start without them.",
         "Ports are bound to 127.0.0.1 only. init: true makes docker stop shut down gracefully.",
         "A separate fault overlay (compose.omar-faults.yaml) starts extra instances that produce real 500 and "
         "503 errors for the demonstration."],
        ["Anyone can run the whole system with one command, with the same versions I tested.",
         "Services find each other by name (http://threat-intelligence:5004), just like in a real deployment.",
         "Non-root containers, no secrets in images and localhost-only ports are security best practice, "
         "which matters for a security project.",
         "Health checks let Compose wait until a service is actually ready, not just started."])

doc.add_heading("Postman", level=2)
benefit("Built the collection “Omar Tabsh - Sprint II” with 33 requests in 7 folders.",
        ["**Setup:** creates known records, used to show that data survives a restart.",
         "**One folder per service:** 400, 401, 403, 404, 500 and 503 for each service.",
         "**One folder per enhancement:** feed preview and import, metrics with and without the token, and "
         "the circuit breaker cycle.",
         "Every request has Postman test scripts (71 assertions in total) that check the status code and "
         "the consistent error body, so the whole collection can be run with the Collection Runner.",
         "Base URLs are collection variables. Tokens are generated locally, kept as local values only and "
         "never shared or committed."],
        ["It is living documentation: each request is a real example of how to call my API and what "
         "it returns.",
         "The status-code requirement is shown on the real running containers, not just described.",
         "The built-in assertions mean the same requests double as a quick regression check."])

doc.add_heading("Profiling", level=2)
benefit("Profiled each service with cProfile, line_profiler, memory_profiler and tracemalloc, on the same "
        "workload, inputs and machine before and after one optimization each.",
        ["**Threat Intelligence:** 15.25 s to 11.25 s (-26%). One SQLite connection per insert instead of three.",
         "**Audit Logging:** 4.70 s to 1.33 s (-72%). Date filter rewritten as a range, so SQLite uses the "
         "timestamp index (SCAN changed to SEARCH).",
         "**Security Reports:** 5.85 s to 2.53 s (-57%). The four summary sources are fetched concurrently.",
         "The output SHA-256 is identical before and after. A WAL-mode idea was measured and rejected because "
         "it did not help."],
        ["Measuring first meant I fixed the real bottleneck instead of guessing.",
         "Rejecting an idea that didn't help shows the decisions were data-driven."])

doc.add_heading("HTTP status codes and error handling", level=2)
benefit("Every service returns the right code with one consistent JSON error body.",
        ["**400** invalid input. **401** missing or invalid token. **403** valid token but wrong role. "
         "**404** not found.",
         "**500** returns only “Internal server error” and a reference ID. The full error is logged "
         "under the same ID.",
         "**503** when the database is locked or a dependency is down, with a Retry-After header. The feed "
         "also returns 502 when it sends bad data."],
        ["Clients can react correctly: retry on 503, fix the request on 400, log in on 401.",
         "Hiding internals in a 500 prevents leaking SQL, file paths or stack traces to an attacker, while "
         "the reference still lets a developer find the cause."])

doc.add_heading("The three enhancements", level=2)
table([
    ["Enhancement", "What it does", "Why it is beneficial"],
    ["1. External threat feed (Threat Intelligence)",
     "Preview and import indicators from an external feed (a mock with synthetic data). Normalizes types and "
     "severity, records the source, rejects malformed entries and skips duplicates. Bounded timeouts: 503 "
     "if slow, 502 if the data is invalid.",
     "Analysts get new threat indicators automatically instead of typing them in. Untrusted input is "
     "validated and cleaned before it is stored."],
    ["2. Monitoring dashboard (Audit Logging)",
     "/metrics endpoint protected by a token. Prometheus scrapes it every 5 s. Grafana shows 9 panels: "
     "availability, records stored, requests per second, access denied, volume by endpoint, responses by "
     "status code, error rate, latency p50/p95 and audit events by severity.",
     "Problems are visible at a glance. A spike in 401 or 403 responses can mean an attack, which "
     "matters in a security system."],
    ["3. Circuit breaker (Security Reports)",
     "One breaker per upstream service. Closed, then open after 3 consecutive failures, then half-open "
     "after 20 s with one trial request. Fails fast with 503 and Retry-After. GET /reports/circuits shows "
     "the states.",
     "One dead service doesn't make every report hang. Reports protects itself and recovers "
     "automatically without a restart."],
], [1.6, 2.7, 2.4])

doc.add_heading("GitHub workflow", level=2)
benefit("Worked on my own branches and delivered through pull requests.",
        ["Sprint I: branch omar-tabsh-services, merged into main through PRs #1 and #3.",
         "Sprint II: branch omar-sprint-2, starting from the submitted Sprint I commit, with the evidence, "
         "Postman collection, slides and this guide."],
        ["Teammates can review my changes before they reach main, and the history shows exactly what I "
         "contributed and when."])

# Part 3 -----------------------------------------------------------------------------------------
page_break()
doc.add_heading("Part 3 - If the professor asks about tests", level=1)
doc.add_heading("My 30-second answer", level=2)
say("I test at two levels: automated tests with pytest, and API checks in Postman. In Sprint II I added 93 "
    "pytest test cases for my three services, and the whole team suite, 313 tests, passes. They cover four "
    "things: business rules, like duplicate threats and logs that can't be modified; access control, so 401 "
    "versus 403 for each role; boundaries, like the exact maximum length and month-end dates; and failures, "
    "like a locked database, a slow upstream or a broken feed. Every test uses a temporary SQLite database "
    "and local servers on free ports, so they never touch real data. Coverage is 95 to 96 percent for each "
    "service, and make test runs everything with coverage and a JUnit report.")

doc.add_heading("What the tests cover", level=2)
table([
    ["Service", "Main test groups", "Result"],
    ["Threat Intelligence",
     "Repository (stored record is exactly what was sent, duplicates, batch insert) - Feed normalization "
     "(confidence boundaries, severity, markup stripped, length limits) - Feed client (timeout within the "
     "bound, bad answers, unsafe URL refused, unreachable feed) - Feed endpoints (preview stores nothing, "
     "re-import is idempotent, admin-only, 503 and 502) - Status codes 400/401/403/404/500/503",
     "74 tests pass, 95% coverage"],
    ["Audit Logging",
     "Date-search optimization (day boundaries, same rows as the old query, query plan uses the index, "
     "month-end) - Validation and immutability (trigger blocks updates, PUT/PATCH return 405) - Metrics "
     "(disabled without a token, token required, counts real traffic) - Status codes incl. 500 and 503",
     "39 tests pass, 96% coverage"],
    ["Security Reports",
     "Circuit breaker unit tests with a fake clock (opens after threshold, success resets, half-open trial, "
     "failed trial re-opens, client errors don't open it) - Breaker in the running service (full cycle, slow "
     "upstream cut by the timeout, 5xx becomes 502) - Concurrent summary equals the sequential one - Status "
     "codes",
     "42 tests pass, 96% coverage"],
], [1.3, 4.0, 1.4])
para("Totals for each service include its Sprint I tests. The 93 new Sprint II cases are in "
     "tests/omar_sprint2. The full team suite is 313 passed.", color=GREY, size=10)

doc.add_heading("Follow-up questions and answers", level=2)
qa = [
    ("How do you test the circuit breaker without waiting 20 seconds?",
     "The breaker takes a clock, and the unit tests pass in a fake clock that I move forward by hand. So "
     "“20 seconds later” is instant. There is also a test against the real service with a stopped "
     "upstream that checks the full open, half-open and closed cycle."),
    ("How do you test a 503 for a locked database?",
     "The test holds a write lock on the temporary SQLite file and shortens the busy timeout to 0.2 seconds, "
     "then checks that the API answers 503 with a Retry-After header instead of hanging or crashing."),
    ("How do you test that a 500 doesn't leak details?",
     "One test makes the code fail with an error message containing a fake password and file path, then "
     "checks the response says only “Internal server error” with a reference, and the password "
     "and path never appear. Another renames the database table on purpose and checks the table name doesn't "
     "leak."),
    ("How do you know your optimization didn't change the results?",
     "One test runs the new range query and the old Sprint I query on the same data and checks they return "
     "the same rows. Another checks the query plan actually uses the timestamp index. For Reports, a test "
     "checks the concurrent summary equals the sequential one. On top of that, the profiling run compares "
     "SHA-256 hashes of the output."),
    ("Are these unit tests or integration tests?",
     "Both. The breaker and feed normalization have pure unit tests. The endpoint tests call the real Flask "
     "app with real tokens and a real SQLite file, so routing, auth, validation and the database are tested "
     "together. The Reports and feed tests also start real local HTTP servers to act as the upstream "
     "services."),
    ("What about the remaining 4 to 5 percent that isn't covered?",
     "It is mainly the python app.py development entry point (the containers start the service with waitress "
     "instead), a few rare network errors that happen in the middle of reading a response, and some "
     "defensive validation branches. Every line is listed in the coverage report under “Missing”."),
    ("How do you run the tests?",
     "make test in a service folder runs that service's tests with coverage. python -m pytest at the "
     "repository root runs all 313."),
    ("Are the Postman requests tested too?",
     "Yes. Every request has test scripts that check the status code and the consistent error body, 71 "
     "assertions in total, so the whole collection can be run at once with the Collection Runner."),
]
for question, answer in qa:
    labelled("Q:", question)
    paragraph = runs(doc.add_paragraph(), answer)
    paragraph.paragraph_format.left_indent = Inches(0.3)
    paragraph.paragraph_format.space_after = Pt(8)

# Part 4 -----------------------------------------------------------------------------------------
doc.add_heading("Part 4 - Other likely questions", level=1)
for question, answer in [
    ("What is the difference between 401 and 403?",
     "401 means we don't know who you are: the token is missing or invalid. 403 means we know who you are, "
     "but your role isn't allowed to do that."),
    ("Where are the secrets kept?",
     "In files under deploy/omar/secrets, which is git-ignored, mounted into the containers as Compose secrets. "
     "Nothing is in an image or in the repository."),
    ("Is the threat feed real?",
     "It's a mock feed with synthetic data, so the demo is repeatable and works offline. It also has fault modes "
     "(slow, invalid JSON) to show the 503 and 502 cases. Pointing it at a real feed only needs the URL setting."),
    ("Why these breaker numbers?",
     "It opens after 3 consecutive failures and tries again after 20 seconds. With short timeouts, a dead "
     "service costs at most a few slow requests before the breaker protects everyone else."),
    ("Why is the metrics endpoint protected?",
     "Metrics reveal traffic patterns and error rates, which is useful information for an attacker, so only "
     "Prometheus with the metrics token can read them."),
    ("What would you do next?",
     "Use a real threat feed with an API key, add alerts in Grafana (for example on a spike of 403s), and move "
     "from SQLite to a server database if many users write at the same time."),
]:
    labelled("Q:", question)
    paragraph = runs(doc.add_paragraph(), answer)
    paragraph.paragraph_format.left_indent = Inches(0.3)
    paragraph.paragraph_format.space_after = Pt(8)

# Part 5 -----------------------------------------------------------------------------------------
doc.add_heading("Part 5 - Before the demo, and if something goes wrong", level=1)
doc.add_heading("10 minutes before", level=2)
bullets([
    "Double-click demo-0-start-all.cmd. Six containers should be up, and the three services healthy.",
    "Open, in Alt+Tab order: PowerPoint (slide 1), Docker Desktop, Postman (Variables tab closed so no tokens "
    "are on screen), Chrome with the GitHub branch tab and the Grafana tab.",
    "Send one Postman request to confirm the tokens still work.",
    "Turn on Do Not Disturb, and close anything showing passwords or tokens.",
], style="List Number")
doc.add_heading("If something goes wrong", level=2)
table([
    ["Problem", "What to do"],
    ["401 “Invalid authentication token” on a request that should work",
     "The demo tokens expired (they last 3 days). Regenerate them with scripts/omar/postman_environment.py "
     "and paste the new values into the collection variables."],
    ["A service is not healthy in Docker", "Run demo-0-start-all.cmd again and wait for it to finish."],
    ["The 4th breaker request still says “not reachable”",
     "Send it once more. The breaker opens after 3 failures in a row."],
    ["Recovered report still returns 503", "Wait a few more seconds. The cooldown is 20 seconds."],
    ["Grafana panels look empty", "Set the time range to “Last 15 minutes” and wait one 5-second "
                                  "refresh."],
    ["Postman click does nothing", "The first click focused the window. Click Send again."],
], [2.6, 4.1])

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUTPUT)
print(f"Saved {OUTPUT.relative_to(ROOT)}")
