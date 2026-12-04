# Requirement 2 and coverage evidence (plus the SQLite micro-benchmark) under the capture tool
# Omar Tabsh - 202400798
#   python -m scripts.omar.evidence.run_test_evidence
import os
import shutil
import sys
from pathlib import Path

from scripts.omar.evidence.capture_console import EVIDENCE, ROOT, capture

PY = sys.executable
SPRINT1_TESTS = {"threat_intelligence": "tests/test_threat_intelligence.py",
                 "audit_logging": "tests/test_audit_logging.py",
                 "security_reports": "tests/test_security_reports.py"}

for service in SPRINT1_TESTS:
    capture(f"make-{service}-test", f"services/{service}", ["make", "test"])
    shutil.copy(ROOT / "services" / service / "pytest-report.xml", EVIDENCE / f"pytest-{service}.xml")
    # Coverage of the BASELINE code with its Sprint I tests (separate worktree of ede132d)
    capture(f"coverage-{service}-before", "../omar435-baseline",
            [PY, "-m", "pytest", SPRINT1_TESTS[service], "-q", "-p", "no:cacheprovider",
             f"--cov=services.{service}", "--cov-report=term-missing"],
            show=f"python -m pytest {SPRINT1_TESTS[service]} -q --cov=services.{service} --cov-report=term-missing")

capture("pytest-regression", ".", [PY, "-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider",
                                   "--junitxml=docs/omar/evidence/pytest-regression.xml"],
        show="python -m pytest -q -rs --junitxml=docs/omar/evidence/pytest-regression.xml")
capture("sqlite-commit-experiment", ".", [PY, "scripts/omar/sqlite_commit_experiment.py"],
        show="python scripts/omar/sqlite_commit_experiment.py")
