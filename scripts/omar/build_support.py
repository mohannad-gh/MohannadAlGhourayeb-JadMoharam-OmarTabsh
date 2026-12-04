# Shared PyBuilder helpers for Omar Tabsh's three services
# Omar Tabsh - 202400798
#
# Each service's build.py stages ONLY the code that service needs (its own package plus the
# shared common/ modules it imports) into target/stage, then PyBuilder's distutils plugin builds
# a wheel and an sdist from that stage. A deployable zip (stage + Dockerfile + runtime
# requirements) is produced as well.

import shutil
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
RUNTIME_REQUIREMENTS = ROOT / "requirements-omar.txt"

# common/ modules imported by Omar Tabsh's services (Jad's jad_support.py is not needed)
COMMON_MODULES = ("__init__", "app_setup", "audit_client", "audit_events", "auth", "config", "database",
                  "omar_errors", "responses", "roles")


def runtime_dependencies():
    """[(name, '==version'), ...] from requirements-omar.txt."""
    pairs = []
    for line in RUNTIME_REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            name, version = line.split("==")
            pairs.append((name, f"=={version}"))
    return pairs


def stage_service(service, stage_dir):
    """Copy the runtime Python code of one service into stage_dir; return the copied paths."""
    stage_dir = Path(stage_dir)
    shutil.rmtree(stage_dir, ignore_errors=True)
    sources = [ROOT / "common" / f"{module}.py" for module in COMMON_MODULES]
    sources.append(ROOT / "services" / "__init__.py")
    sources += sorted(path for path in (ROOT / "services" / service).glob("*.py") if path.name != "build.py")
    for source in sources:
        target = stage_dir / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    return [path.relative_to(ROOT) for path in sources]


def deployable_zip(service, version, stage_dir, target_dir):
    """Zip the staged code with the Dockerfile and runtime requirements (a Docker build context)."""
    archive = Path(target_dir) / f"{service}-{version}-deploy.zip"
    extras = [RUNTIME_REQUIREMENTS, ROOT / "services" / service / "Dockerfile"]
    with ZipFile(archive, "w", ZIP_DEFLATED) as bundle:
        for path in sorted(Path(stage_dir).rglob("*.py")):
            bundle.write(path, path.relative_to(stage_dir))
        for path in extras:
            bundle.write(path, path.relative_to(ROOT))
    return archive
