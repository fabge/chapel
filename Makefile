PYTHON ?= python
.PHONY: evaluate accept scene

scene:
	$(PYTHON) walkthrough.py
	$(PYTHON) lighting.py
	npm run build

evaluate:
	mkdir -p review
	$(PYTHON) cameras.py
	node capture.mjs
	$(PYTHON) evaluate.py

accept:
	mkdir -p review/baseline
	cp review/*-Browser.png review/*-Cycles.png review/cameras.json review/baseline/
