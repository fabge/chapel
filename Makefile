PYTHON ?= python
.PHONY: evaluate accept scene test

scene:
	$(PYTHON) walkthrough.py
	$(PYTHON) icons.py
	$(PYTHON) lighting.py
	npm run build

test:
	node test.mjs

evaluate:
	mkdir -p review
	$(PYTHON) cameras.py
	node capture.mjs
	$(PYTHON) evaluate.py

accept:
	mkdir -p review/baseline
	cp review/*-Browser.png review/*-Cycles.png review/cameras.json review/baseline/

.PHONY: publish
publish: test
	git fetch origin gh-pages
	@set -e; \
	page=$$(git hash-object -w Walk.html); \
	favicon=$$(git hash-object -w favicon.ico); \
	touch=$$(git hash-object -w apple-touch-icon.png); \
	domain=$$(git rev-parse origin/gh-pages:CNAME); \
	tree=$$(printf '100644 blob %s\t%s\n' "$$domain" CNAME "$$page" index.html "$$favicon" favicon.ico "$$touch" apple-touch-icon.png | git mktree); \
	if test "$$tree" != "$$(git rev-parse 'origin/gh-pages^{tree}')"; then \
		commit=$$(git commit-tree "$$tree" -p origin/gh-pages -m 'Publish Gerchsheim walkthrough'); \
		git push origin "$$commit:refs/heads/gh-pages"; \
	fi
