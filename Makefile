.PHONY: setup docs test lint lint-ontology

# Create a virtual environment and install the project with dev tools.
setup:
	test -d .venv || uv venv .venv
	uv pip install --python .venv -e ".[dev]"

# Regenerate docs/ontology.md from the ontology.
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
