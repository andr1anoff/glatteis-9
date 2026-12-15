PYTHON = .venv/bin/python

all: page test

.venv: requirements.txt
	python3 -m venv .venv
	.venv/bin/pip install --quiet -r requirements.txt

data: .venv
	$(PYTHON) download.py
	$(PYTHON) analyse.py
	$(PYTHON) nine.py

page: data
	$(PYTHON) render.py

poster: page
	node plakat.js

test: .venv
	$(PYTHON) -m pytest -q

.PHONY: all data page poster test
