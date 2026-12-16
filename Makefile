PYTHON ?= python
RUN_PIPELINE = $(PYTHON) -c "import runpy, sys; sys.path.insert(0, 'src'); sys.argv = ['pl_model.pipeline', '--stage', '$(1)']; runpy.run_module('pl_model.pipeline', run_name='__main__')"

.PHONY: data features train evaluate export pipeline test lint

data:
	$(PYTHON) phase2_data.py build --benchmark-source market_average_closing

features:
	$(call RUN_PIPELINE,features)

train:
	$(call RUN_PIPELINE,train)

evaluate:
	$(call RUN_PIPELINE,evaluate)

export:
	$(call RUN_PIPELINE,export)

pipeline:
	$(call RUN_PIPELINE,all)

test:
	$(PYTHON) -m pytest -q

lint:
	$(PYTHON) -m ruff check .
