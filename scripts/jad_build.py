"""Assemble a reproducible source distribution for one independently deployed service."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def package(service, destination):
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination / f"{service}-2.0.zip"
    paths = [*sorted((ROOT / "common").glob("*.py")),
             *sorted((ROOT / "services" / service).glob("*.py")),
             ROOT / "services/__init__.py", ROOT / "database/schema_jad_moharam.sql",
             ROOT / "requirements-jad.txt", ROOT / f"services/{service}/Dockerfile"]
    with ZipFile(archive, "w", ZIP_DEFLATED) as bundle:
        for path in paths:
            bundle.write(path, path.relative_to(ROOT))
    print(f"Packaged {len(paths)} files in {archive}")
