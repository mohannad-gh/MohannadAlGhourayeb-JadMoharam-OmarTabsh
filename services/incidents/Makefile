PYTHON ?= python
PYB ?= pyb
.PHONY: install build test clean package
install:
	$(PYTHON) -m pip install -r ../../requirements-jad-dev.txt
build:
	$(PYB) assemble
test:
	$(PYTHON) -m pytest ../../tests/sprint2/test_incidents.py ../../tests/sprint2/test_status.py -k "incidents" --cov=services.incidents --cov=common.jad_support --cov-report=term-missing
package: build
	$(PYTHON) -m zipfile -l target/incidents-2.0.zip
clean:
	$(PYTHON) -c "from pathlib import Path; import shutil; shutil.rmtree('target', ignore_errors=True); Path('.coverage').unlink(missing_ok=True)"
