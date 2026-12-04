from pathlib import Path
from zipfile import ZipFile
from pybuilder.core import Project, init, task

name = "vulnerabilities"
version = "2.0"
default_task = "package"

@init
def configure(project: Project):
    for requirement in Path("requirements.txt").read_text().splitlines():
        package, version = requirement.split("==")
        project.depends_on(package, "==" + version)

@task
def package():
    """Package the service sources and deployment manifest."""
    Path("target").mkdir(exist_ok=True)
    with ZipFile("target/vulnerabilities.zip", "w") as archive:
        for filename in ("app.py", "models.py", "requirements.txt", "Dockerfile"):
            archive.write(filename)
