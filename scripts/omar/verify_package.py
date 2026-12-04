# Inspect the packages PyBuilder produced for one of Omar Tabsh's services
# Omar Tabsh - 202400798
#
#   python -m scripts.omar.verify_package threat_intelligence services/threat_intelligence/target
#
# Lists every file in the wheel, the sdist and the deployable zip, and fails (exit 1) if a file
# the service needs at run time is missing.

import os
import sys
import tarfile
from pathlib import Path
from zipfile import ZipFile

from scripts.omar.build_support import COMMON_MODULES

ENTRY_MODULES = {
    "threat_intelligence": ("app", "routes", "models", "repository", "feed", "feed_routes"),
    "audit_logging": ("app", "routes", "models", "repository", "metrics"),
    "security_reports": ("app", "routes", "data_sources", "report_builder", "circuit_breaker"),
}


def section(name):
    """Under the evidence capture tool: screenshot this part of the listing, then clear the screen."""
    if os.environ.get("OMAR_SNAPSHOTS") == "1":
        print(f"[[snapshot:{name}]]\n[[clear]]", flush=True)


def required_files(service):
    files = [f"common/{module}.py" for module in COMMON_MODULES]
    files.append("services/__init__.py")
    files += [f"services/{service}/{module}.py" for module in ENTRY_MODULES[service]]
    return files


def check(label, names, required):
    print(f"\n{label}: {len(names)} entries")
    for name in sorted(names):
        print(f"  {name}")
    missing = [path for path in required if not any(name.endswith(path) for name in names)]
    print(f"  -> required runtime files present: {len(required) - len(missing)}/{len(required)}")
    for path in missing:
        print(f"  MISSING {path}")
    return not missing


def main(service, target):
    target = Path(target)
    required = required_files(service)
    wheel = next(target.glob("dist/*/dist/*.whl"))
    sdist = next(target.glob("dist/*/dist/*.tar.gz"))
    deploy = next(target.glob("*-deploy.zip"))
    metadata = next(n for n in ZipFile(wheel).namelist() if n.endswith("METADATA"))
    requires = [line for line in ZipFile(wheel).read(metadata).decode().splitlines() if line.startswith("Requires-Dist")]
    ok = check(f"Wheel {wheel.name}", ZipFile(wheel).namelist(), required)
    print("\nWheel dependencies (METADATA):\n  " + "\n  ".join(requires))
    section("wheel")
    ok &= check(f"Source distribution {sdist.name}",
                [m.name for m in tarfile.open(sdist).getmembers() if m.isfile()], required)
    section("sdist")
    ok &= check(f"Deployable zip {deploy.name}", ZipFile(deploy).namelist(),
                required + ["requirements-omar.txt", f"services/{service}/Dockerfile"])
    print("\nPACKAGE CHECK " + ("PASSED" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
