# Build docs/omar/Sprint II - Omar Tabsh.docx from the recorded evidence
# Omar Tabsh - 202400798
#
#   python -m scripts.omar.report.build_report
#
# Every number in the report is read from docs/omar/evidence (profiling JSON, pytest JUnit XML,
# transcripts); every figure is a screenshot from docs/omar/screenshots taken during real runs.

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.omar.report.docx_helpers import Report

ROOT = Path(__file__).resolve().parents[3]
DOCS = ROOT / "docs" / "omar"
EVIDENCE = DOCS / "evidence"
OUTPUT = DOCS / "Sprint II - Omar Tabsh.docx"

SERVICES = {
    "threat_intelligence": ("Threat Intelligence", "Service 4", 5004),
    "audit_logging": ("Security Audit Logging", "Service 5", 5005),
    "security_reports": ("Security Reports", "Service 6", 5006),
}
R1, R2, R3, R4, R5 = ("Req. 1 Build automation", "Req. 2 Pytest", "Req. 3 Docker", "Req. 4 Profiling",
                      "Req. 5 HTTP status codes")


def evidence_text(name):
    return (EVIDENCE / name).read_text(encoding="utf-8")


def profile(service, label):
    return json.loads((EVIDENCE / f"profile-{service}-{label}.json").read_text())


def junit_counts(path):
    root = ET.parse(path).getroot()
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    tests, failures, errors, skipped = (int(suite.get(k, 0)) for k in ("tests", "failures", "errors", "skipped"))
    return {"tests": tests, "passed": tests - failures - errors - skipped, "failed": failures, "errors": errors,
            "skipped": skipped, "time": float(suite.get("time", 0))}


def pytest_summary(transcript):
    match = re.findall(r"=+ (.*?(?:passed|failed|error).*?) in [\d.]+s", evidence_text(transcript))
    return match[-1] if match else "see transcript"


def coverage_total(transcript):
    match = re.findall(r"^TOTAL\s+(\d+)\s+(\d+)\s+(\d+%)", evidence_text(transcript), re.M)
    return match[-1] if match else ("?", "?", "?")


def main():
    from scripts.omar.report import sections
    import sys
    report = Report(DOCS / "screenshots")
    report.allow_missing = "--draft" in sys.argv
    sections.build(report, globals())
    if report.missing:
        print(f"DRAFT: {len(report.missing)} screenshots missing: {report.missing}")
    report.save(OUTPUT)
    print(f"Saved {OUTPUT.relative_to(ROOT)} with {report.figure_number} figures")
    unused = sorted({p.stem for p in (DOCS / 'screenshots').glob('*.png')} - set(report.used_figures))
    print(f"Screenshots not placed in the report: {unused}")


if __name__ == "__main__":
    main()
