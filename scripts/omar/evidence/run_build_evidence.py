# Run requirements 1 and 2 (PyBuilder/Makefile, pytest) for each service under the capture tool
# Omar Tabsh - 202400798
#   python -m scripts.omar.evidence.run_build_evidence [service ...]
import os
import sys

from scripts.omar.evidence.capture_console import capture

os.environ["OMAR_SNAPSHOTS"] = "1"
for service in sys.argv[1:] or ("threat_intelligence", "audit_logging", "security_reports"):
    cwd = f"services/{service}"
    for target in ("clean", "install", "build", "test", "package"):
        capture(f"make-{service}-{target}", cwd, ["make", target])
