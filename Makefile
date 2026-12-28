.PHONY: setup data lakehouse graph validate tour app export sop-data build docs test lint lint-ontology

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

# Regenerate the graph views and DDL (graph/, docs/graph.md), then run the example graph queries.
graph:
	.venv/bin/python -m vera_ekg.graph

# Answer every competency question from the graph, compare with the answer key, and run the quality checks.
validate:
	.venv/bin/python -m vera_ekg.validation

# A short tour of the access layer (find_entity, traverse, get_metrics, explain_change, personas).
tour:
	.venv/bin/python -m vera_ekg.access

# Run the Vera IBP web app on http://127.0.0.1:8000 (needs `make build` first). See docs/app.md.
app:
	.venv/bin/python -m vera_ekg.webapp

# Copy the gold tables and the graph into exports/halvern.duckdb and CSVs, for other tools. See docs/data.md.
export:
	.venv/bin/python -m vera_ekg.export

# Dummy data for the S&OP pilot demo (Ostrand Home, 80 tables) in data/sop/. See docs/sop-data.md.
sop-data:
	.venv/bin/python -m vera_ekg.sop

# Everything: data, the lakehouse, the graph, then validation.
build: data lakehouse graph validate

# Regenerate docs/ontology.md, docs/sources.md, docs/mappings.md, and the graph files and docs/graph.md.
docs:
	.venv/bin/python -m vera_ekg.gen_docs
	.venv/bin/python -m vera_ekg.graph

# Run the test suite.
test:
	.venv/bin/pytest -q

lint:
	.venv/bin/ruff check src tests

# Check the ontology with LinkML's own linter.
lint-ontology:
	.venv/bin/linkml-lint --ignore-warnings ontology/ibp.yaml
