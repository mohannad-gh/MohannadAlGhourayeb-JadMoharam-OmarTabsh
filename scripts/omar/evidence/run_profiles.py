# Run the before/after profiling of all three services under the evidence capture tool
# Omar Tabsh - 202400798
#   python -m scripts.omar.evidence.run_profiles ../omar435-baseline
import os
import sys

from scripts.omar.evidence.capture_console import capture

BASELINE = sys.argv[1] if len(sys.argv) > 1 else "../omar435-baseline"
os.environ["OMAR_SNAPSHOTS"] = "1"
for service in sys.argv[2:] or ("threat_intelligence", "audit_logging", "security_reports"):
    for label, source in (("before", BASELINE), ("after", ".")):
        name = f"profile-{service}-{label}"
        capture(name, ".", [sys.executable, "scripts/omar/profile_service.py", service, "--source", source,
                            "--label", label, "--output", f"docs/omar/evidence/{name}.json"],
                show=f"python scripts/omar/profile_service.py {service} --source {source} --label {label}")
