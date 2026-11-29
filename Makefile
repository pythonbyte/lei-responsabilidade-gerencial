.PHONY: data fetch build test crap serve shots og

UV = uv run
PY = PYTHONPATH=src $(UV) python

data: fetch build   ## baixa as fontes oficiais e regenera docs/data e docs/geo

fetch:
	$(PY) -m lrg fetch

build:
	$(PY) -m lrg build

test:
	$(UV) pytest

crap:
	$(UV) coverage run -m pytest
	$(UV) coverage json -q -o coverage.json
	$(UV) python scripts/crap.py

serve:
	python3 -m http.server 8000 --directory docs

shots:   ## prints do site publicado (ou BASE=http://127.0.0.1:8000/)
	$(UV) python scripts/screenshots.py $(or $(BASE),https://pythonbyte.github.io/lei-responsabilidade-gerencial/) docs/prints

og:      ## imagem de prévia de link (docs/og-image.png), a partir de docs/data e docs/geo
	$(UV) python scripts/og_image.py
