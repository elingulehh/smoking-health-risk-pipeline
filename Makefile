.PHONY: install ingest transform export report pipeline demo test dashboard docs

install:
	pip install -r requirements.txt

ingest:          ## pull WHO GHO data into DuckDB
	python -m ingestion.run

transform:       ## build and test dbt models
	cd transform && dbt build --profiles-dir .

export:          ## write marts to Parquet for the dashboard
	python -m ingestion.export

report:          ## regenerate REPORT.md
	python -m analysis.report

pipeline: ingest transform export report

demo:            ## run end to end offline on synthetic fixtures (writes to a separate warehouse)
	WAREHOUSE_PATH=$(CURDIR)/data/demo.duckdb python -m ingestion.run --fixtures tests/fixtures
	cd transform && WAREHOUSE_PATH=$(CURDIR)/data/demo.duckdb dbt build --profiles-dir .

test:
	pytest -q

dashboard:
	streamlit run dashboard/app.py

docs:            ## browse dbt docs and lineage graph
	cd transform && dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .
