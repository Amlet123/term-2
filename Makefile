PYTHON ?= python3
CONFIG ?= configs/real_express.json

.PHONY: run test lint

run:
	$(PYTHON) src/depviz.py --config $(CONFIG)

test:
	$(PYTHON) -m unittest discover -s tests -t . -v

lint:
	$(PYTHON) -m flake8 --max-line-length=80 src tests
