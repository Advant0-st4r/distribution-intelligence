.PHONY: install test smoke verify build
install:
	python -m pip install -e '.[test]'
test:
	python -m pytest -q
smoke:
	rm -rf var/example-run
	PYTHONPATH=src python -m distribution_intelligence.cli run --input examples/run-input.json --output-dir var/example-run
	PYTHONPATH=src python -m distribution_intelligence.cli validate-run var/example-run
	PYTHONPATH=src python -m distribution_intelligence.cli gate --input examples/gate-input.json --output var/gate-output.json
verify: test smoke
build:
	python -m build
