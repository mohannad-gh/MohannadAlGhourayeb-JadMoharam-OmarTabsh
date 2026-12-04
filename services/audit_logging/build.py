# PyBuilder build for Service 5 - Security Audit Logging (Sprint II)
# Omar Tabsh - 202400798
#
#   pyb                 clean, stage sources, build wheel + sdist, make the deploy zip
#   pyb install_dependencies
#
# Run from this directory (the Makefile does this).

import sys
from pathlib import Path

from pybuilder.core import Author, after, before, init, use_plugin

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.omar.build_support import deployable_zip, runtime_dependencies, stage_service  # noqa: E402

use_plugin("python.core")
use_plugin("python.install_dependencies")
use_plugin("python.distutils")

SERVICE = "audit_logging"
name = "omar-audit-logging"
version = "2.0.0"
summary = "Security Audit Logging service (Service 5) with Prometheus metrics for the monitoring dashboard"
description = "Sprint II build of Omar Tabsh's Security Audit Logging REST service for EECE 435L."
authors = [Author("Omar Tabsh", "")]
license = "Coursework - EECE 435L"
url = "https://github.com/mohannad-gh/MohannadAlGhourayeb-JadMoharam-OmarTabsh"
requires_python = ">=3.12"
default_task = ["clean", "publish"]


@init
def configure(project):
    project.set_property("dir_source_main_python", "target/stage")
    project.set_property("dir_source_main_scripts", "target/no-scripts")
    project.set_property("distutils_commands", ["sdist", "bdist_wheel"])
    project.set_property("distutils_upload_skip", True)
    for dependency, version_spec in runtime_dependencies():
        project.depends_on(dependency, version_spec)


@before("prepare")
def stage_sources(project, logger):
    copied = stage_service(SERVICE, Path(project.basedir) / "target" / "stage")
    logger.info("Staged %d runtime files for %s", len(copied), SERVICE)


@after("publish")
def build_deploy_zip(project, logger):
    target = Path(project.basedir) / "target"
    archive = deployable_zip(SERVICE, project.version, target / "stage", target)
    logger.info("Deployable archive: %s", archive.relative_to(project.basedir))
