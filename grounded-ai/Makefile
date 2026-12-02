# Grounded.ai - run from the grounded-ai folder.
PYTHON ?= python

.PHONY: install run test evaluate ingest deploy

install:
	$(PYTHON) -m pip install -r requirements-dev.txt

run:
	$(PYTHON) -m uvicorn app.main:app --reload

test:
	$(PYTHON) -m pytest

evaluate:
	$(PYTHON) scripts/evaluate.py

ingest:
	$(PYTHON) scripts/ingest_folder.py sample_corpus

deploy:
	npx vercel --prod
