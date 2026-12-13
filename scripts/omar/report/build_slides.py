# Build the 5-minute demo deck for Omar Tabsh's Sprint I + Sprint II work
# Omar Tabsh - 202400798
#
#   python -m scripts.omar.report.build_slides
#
# Output: docs/omar/presentation/Omar-Tabsh-Sprint-I-II-Demo.pptx (numbers read from docs/omar/evidence)

import json
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[3]
SHOTS = ROOT / "docs" / "omar" / "screenshots"
EVIDENCE = ROOT / "docs" / "omar" / "evidence"
OUTPUT = ROOT / "docs" / "omar" / "presentation" / "Omar-Tabsh-Sprint-I-II-Demo.pptx"

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
BLUE = RGBColor(0x2E, 0x75, 0xB6)
GREY = RGBColor(0x55, 0x5B, 0x66)
LIGHT = RGBColor(0xEE, 0xF2, 0xF7)
GREEN = RGBColor(0x2E, 0x8B, 0x57)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def text(slide, left, top, width, height, lines, size=18, color=GREY, bold_first=False, align=None):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    for index, line in enumerate(lines):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        bold = False
        if isinstance(line, tuple):
            line, bold = line
        run = paragraph.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.color.rgb = color
        run.font.bold = bold or (bold_first and index == 0)
        paragraph.space_after = Pt(6)
        if align:
            paragraph.alignment = align
    return box


def header(slide, title, subtitle=None):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()
    text(slide, 0.5, 0.18, 12.3, 0.7, [title], size=30, color=WHITE, bold_first=True)
    if subtitle:
        text(slide, 0.5, 1.15, 12.3, 0.5, [subtitle], size=16, color=BLUE)
    footer = text(slide, 0.5, 7.0, 12.3, 0.4, ["Omar Tabsh - EECE 435L Software Tools Lab - Security Incident "
                                                "Detection and Response System"], size=11)
    return footer


def card(slide, left, top, width, height, title, lines, size=15):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = LIGHT
    shape.line.color.rgb = BLUE
    shape.adjustments[0] = 0.06
    text(slide, left + 0.2, top + 0.12, width - 0.4, 0.5, [title], size=19, color=NAVY, bold_first=True)
    text(slide, left + 0.2, top + 0.62, width - 0.4, height - 0.7, lines, size=size)


def picture(slide, name, left, top, width=None, height=None):
    path = SHOTS / "_trimmed" / f"{name}.png"
    if not path.exists():
        path = SHOTS / f"{name}.png"
    kwargs = {}
    if width:
        kwargs["width"] = Inches(width)
    if height:
        kwargs["height"] = Inches(height)
    return slide.shapes.add_picture(str(path), Inches(left), Inches(top), **kwargs)


def profile(service, label):
    return json.loads((EVIDENCE / f"profile-{service}-{label}.json").read_text())


# 1 - title ---------------------------------------------------------------------------------------
slide = prs.slides.add_slide(BLANK)
background = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
background.fill.solid()
background.fill.fore_color.rgb = NAVY
background.line.fill.background()
text(slide, 0.8, 1.6, 11.7, 1.2, ["Threat Intelligence, Audit Logging and Security Reports"], size=40,
     color=WHITE, bold_first=True)
text(slide, 0.8, 3.35, 11.7, 0.8, ["Sprint I services and Sprint II engineering enhancements"], size=24,
     color=RGBColor(0xC9, 0xD8, 0xEA))
text(slide, 0.8, 4.4, 11.7, 1.6, ["Omar Tabsh (202400798)",
                                  "Team: Mohannad Al Ghourayeb, Jad Moharam, Omar Tabsh",
                                  "EECE 435L Software Tools Lab - Fall 2026-2027"], size=20, color=WHITE)

# 2 - Sprint I ------------------------------------------------------------------------------------
slide = prs.slides.add_slide(BLANK)
header(slide, "Sprint I - three services, 18 APIs", "Flask + SQLite, JWT role checks, JSON over HTTP between services")
card(slide, 0.5, 1.75, 4.0, 3.2, "Threat Intelligence  :5004", [
    "Add / list / get / search / update / delete indicators",
    "IP, domain and hash format validation",
    "Duplicate type + value rejected (409)",
    "Every change sent to the audit log"])
card(slide, 4.67, 1.75, 4.0, 3.2, "Security Audit Logging  :5005", [
    "Create / list / get / search / delete, logs by user",
    "Records can never be modified (no update route + SQLite trigger)",
    "Other services log through a shared service key",
    "Deleting a log writes a LOG_DELETED record"])
card(slide, 8.83, 1.75, 4.0, 3.2, "Security Reports  :5006", [
    "Summary, incidents, assets, threats, vulnerabilities, activity",
    "Computed live from the other services' APIs",
    "Forwards the caller's own token",
    "Clear 502 / 503 when a source fails"])
text(slide, 0.5, 5.2, 12.3, 1.0, [
    "Also mine: the shared common/ package used by all nine services - JWT verification, role checks, the audit "
    "client and the JSON error format. GitHub: 8 Sprint I commits, PRs #1 and #3 merged into main."], size=16)

# 3 - Sprint II overview --------------------------------------------------------------------------
slide = prs.slides.add_slide(BLANK)
header(slide, "Sprint II - requirements 1 to 6 applied to my three services",
       "Branch omar-sprint-2, starting from the submitted Sprint I commit ede132d")
rows = [
    ("1  Build automation", "PyBuilder build.py (wheel, sdist, deploy zip) + Makefile: install, build, test, package, docker, clean"),
    ("2  Pytest", "93 new tests: business rules, access control, boundaries, failures - 313 / 313 team tests pass"),
    ("3  Docker", "3 non-root images, Compose network, named volumes, secrets as runtime files, health checks"),
    ("4  Profiling", "cProfile, line_profiler, memory_profiler, coverage - before vs after one optimization each"),
    ("5  HTTP status codes", "400, 401, 403, 404, 500, 503 shown in Postman for every service; 500 hides internals"),
    ("6  Enhancements", "Threat-intelligence feed - Grafana monitoring dashboard - circuit breaker"),
]
table = slide.shapes.add_table(len(rows), 2, Inches(0.5), Inches(1.75), Inches(12.3), Inches(4.9)).table
table.columns[0].width = Inches(3.1)
table.columns[1].width = Inches(9.2)
for r, (left, right) in enumerate(rows):
    for c, value in enumerate((left, right)):
        cell = table.cell(r, c)
        cell.text = value
        paragraph = cell.text_frame.paragraphs[0]
        paragraph.runs[0].font.size = Pt(17)
        paragraph.runs[0].font.bold = c == 0
        paragraph.runs[0].font.color.rgb = NAVY if c == 0 else GREY
        cell.fill.solid()
        cell.fill.fore_color.rgb = LIGHT if r % 2 == 0 else WHITE

# 4 - Profiling -----------------------------------------------------------------------------------
slide = prs.slides.add_slide(BLANK)
header(slide, "Profiling: measured first, then optimized",
       "Same workload, inputs and machine on the baseline and the new code - identical output digests")
labels = {"threat_intelligence": "Threat Intelligence\n500 creates", "audit_logging": "Audit Logging\n120 date searches",
          "security_reports": "Security Reports\n30 summaries"}
data = CategoryChartData()
data.categories = list(labels.values())
before = [profile(s, "before")["median_wall_seconds"] for s in labels]
after = [profile(s, "after")["median_wall_seconds"] for s in labels]
data.add_series("Before (s)", [round(v, 2) for v in before])
data.add_series("After (s)", [round(v, 2) for v in after])
chart = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.5), Inches(1.7), Inches(6.9), Inches(5.1),
                               data).chart
chart.has_legend = True
chart.legend.position = XL_LEGEND_POSITION.TOP
chart.legend.include_in_layout = False
chart.legend.font.size = Pt(14)
chart.plots[0].has_data_labels = True
chart.plots[0].data_labels.font.size = Pt(13)
chart.plots[0].data_labels.number_format = '0.00"s"'
chart.plots[0].data_labels.number_format_is_linked = False
chart.category_axis.tick_labels.font.size = Pt(13)
chart.value_axis.tick_labels.font.size = Pt(12)
chart.series[0].format.fill.solid()
chart.series[0].format.fill.fore_color.rgb = RGBColor(0xA9, 0xB4, 0xC2)
chart.series[1].format.fill.solid()
chart.series[1].format.fill.fore_color.rgb = BLUE
changes = [100 * (a - b) / b for a, b in zip(after, before)]
text(slide, 7.7, 1.8, 5.2, 5.0, [
    (f"Threat Intelligence {changes[0]:+.0f}%", True),
    "One SQLite connection per insert instead of three",
    (f"Audit Logging {changes[1]:+.0f}%", True),
    "Date filter rewritten as a range so SQLite uses the timestamp index (SCAN -> SEARCH)",
    (f"Security Reports {changes[2]:+.0f}%", True),
    "The four summary sources are fetched concurrently",
    "Memory unchanged; a WAL-mode idea was measured and rejected",
], size=16)

# 5 - Enhancements --------------------------------------------------------------------------------
slide = prs.slides.add_slide(BLANK)
header(slide, "Three professional enhancements - one per service")
card(slide, 0.5, 1.35, 4.0, 2.55, "1  External threat feed", [
    "Preview / import from a feed (mock with synthetic data)",
    "Normalizes types + severity, attributes the source",
    "Rejects malformed, skips duplicates; 503 timeout, 502 bad data"], size=13)
card(slide, 4.67, 1.35, 4.0, 2.55, "2  Monitoring dashboard", [
    "Audit Logging exposes /metrics (token protected)",
    "Prometheus scrapes every 5 s, Grafana shows 9 panels",
    "Request rate, errors, latency, denied access, events"], size=13)
card(slide, 8.83, 1.35, 4.0, 2.55, "3  Circuit breaker", [
    "One breaker per upstream used by Reports",
    "Closed -> open after 3 failures -> half-open trial",
    "Fails fast with 503 + Retry-After, recovers by itself"], size=13)
picture(slide, "postman-feed-import", 0.5, 4.05, height=2.85)
picture(slide, "grafana-dashboard-traffic", 4.9, 4.05, height=2.85)
picture(slide, "postman-breaker-open", 8.83, 4.05, height=2.85)

# 6 - Docker and status codes ---------------------------------------------------------------------
slide = prs.slides.add_slide(BLANK)
header(slide, "Deployment and error handling", "docker compose -f compose.omar.yaml up -d --wait")
picture(slide, "docker-ps", 0.5, 1.75, width=6.4)
text(slide, 0.5, 3.9, 6.4, 2.8, [
    "313 / 313 team tests pass (93 new Sprint II tests for my services)",
    "Each service has its own image; containers talk by service name",
    "Data survives docker compose down / up (named volumes)",
    "Secrets are mounted files - never in an image or in Git",
], size=15)
picture(slide, "postman-ti-500", 7.2, 1.75, height=4.0)
text(slide, 7.2, 5.85, 5.7, 1.0, ["500 shows only 'Internal server error' + a reference; the real cause stays "
                                  "in the server log under the same reference"], size=14)

# 7 - Demo ----------------------------------------------------------------------------------------
slide = prs.slides.add_slide(BLANK)
header(slide, "Live demo")
text(slide, 0.8, 1.6, 11.7, 4.8, [
    ("1.  Docker: running containers and health", True),
    ("2.  Postman: add a threat (201), then 401 vs 403, 400, 404", True),
    ("3.  Threat feed preview: accepted, rejected, duplicates", True),
    ("4.  Grafana dashboard reacting to the requests", True),
    ("5.  Circuit breaker: stop Threat Intelligence, report fails fast", True),
    "",
    "Repository: github.com/mohannad-gh/MohannadAlGhourayeb-JadMoharam-OmarTabsh  (branch omar-sprint-2)",
], size=22, color=NAVY)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(OUTPUT)
print(f"Saved {OUTPUT.relative_to(ROOT)} ({len(prs.slides)} slides)")
