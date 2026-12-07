.PHONY: setup data lakehouse build docs test lint lint-ontology

# Create a virtual environment and install the project with dev tools.
setup:
	test -d .venv || uv venv .venv
	uv pip install --python .venv -e ".[dev]"

# Generate the Halvern mock dataset into data/ (source systems, truth and answer key).
data:
	.venv/bin/python -m vera_ekg.mockgen

# Build bronze, silver and gold Iceberg tables in warehouse/ and compare gold with the truth.
lakehouse:
	.venv/bin/python -m vera_ekg.lakehouse

# Everything: data, then the lakehouse.
build: data lakehouse

# Regenerate docs/ontology.md, docs/sources.md and docs/mappings.md.
docs:
	.venv/bin/python -m vera_ekg.gen_docs

# Run the test suite.
test:
	.venv/bin/pytest -q

lint:
	.venv/bin/ruff check src tests

# Check the ontology with LinkML's own linter.
lint-ontology:
	.venv/bin/linkml-lint --ignore-warnings ontology/ibp.yaml
