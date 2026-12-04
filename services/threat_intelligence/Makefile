# Service 4 - Threat Intelligence (Omar Tabsh) - Sprint II build automation
# Run every target from this directory, e.g.:  make clean install build test package
#
#   install  install runtime + development dependencies (pip)
#   build    PyBuilder: clean, stage this service's sources, build wheel + sdist + deploy zip
#   test     run this service's Sprint I and Sprint II pytest suites with coverage
#   package  build, then list the generated packages and verify the runtime files are present
#   docker   build this service's container image (repository root is the build context)
#   clean    remove generated files (target/, coverage data)

PYTHON ?= python
PYB ?= pyb
ROOT := ../..
SERVICE := threat_intelligence
TESTS := tests/test_threat_intelligence.py tests/omar_sprint2/test_threat_intelligence_sprint2.py
IMAGE := omar-sprint2/threat_intelligence:2.0

.PHONY: install build test package docker clean

install:
	$(PYTHON) -m pip install -r $(ROOT)/requirements-omar-dev.txt

build:
	$(PYB) clean publish

test:
	cd $(ROOT) && $(PYTHON) -m pytest $(TESTS) -p no:cacheprovider --cov=services.$(SERVICE) --cov-report=term-missing --junitxml=services/$(SERVICE)/pytest-report.xml

package: build
	cd $(ROOT) && $(PYTHON) -m scripts.omar.verify_package $(SERVICE) services/$(SERVICE)/target

docker:
	cd $(ROOT) && docker build -f services/$(SERVICE)/Dockerfile -t $(IMAGE) .

clean:
	$(PYTHON) -c "import shutil, pathlib; shutil.rmtree('target', ignore_errors=True); pathlib.Path('pytest-report.xml').unlink(missing_ok=True); pathlib.Path('$(ROOT)/.coverage').unlink(missing_ok=True)"
