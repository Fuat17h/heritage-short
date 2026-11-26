.PHONY: radio film

radio:
	python -m pipeline.run_all --radio-only

film:
	python -m pipeline.run_all