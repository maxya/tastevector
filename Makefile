PYTHON ?= python3
.PHONY: test demo package-check

test:
	$(PYTHON) -m unittest discover -s tests -v

demo:
	$(PYTHON) scripts/demo.py

package-check:
	$(PYTHON) scripts/verify_package.py
