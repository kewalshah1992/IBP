.PHONY: setup data docs test lint lint-ontology

# Create a virtual environment and install the project with dev tools.
setup:
	test -d .venv || uv venv .venv
	uv pip install --python .venv -e ".[dev]"

# Generate the Halvern mock dataset into data/ (source systems, truth and answer key).
data:
	.venv/bin/python -m vera_ekg.mockgen

# Regenerate docs/ontology.md and docs/sources.md from the specs.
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
