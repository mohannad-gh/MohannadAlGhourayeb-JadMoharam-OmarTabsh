.PHONY: install build test clean package
install:
	python -m pip install -r requirements.txt -r ../../scripts/mohannad-dev.txt
build:
	pyb
test:
	python -m pytest -q tests --cov=app --cov=models --cov-report=term-missing
package: build
	python -m zipfile -l target/vulnerabilities.zip
clean:
	rm -rf target .coverage
