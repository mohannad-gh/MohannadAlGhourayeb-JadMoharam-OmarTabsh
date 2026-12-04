from pathlib import Path
import sys

from pybuilder.core import init, task

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.jad_build import package

name = "jad-notifications"
version = "2.0"
summary = "Jad Moharam's notifications backend"
default_task = "assemble"


@init
def configure(project):
    for dependency in (ROOT / "requirements-jad.txt").read_text().splitlines():
        package_name, version = dependency.split("==")
        project.depends_on(package_name, f"=={version}")


@task
def assemble(project):
    package("notifications", Path(project.basedir) / "target")
