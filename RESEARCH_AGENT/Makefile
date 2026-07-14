.PHONY: install run api test docker-build docker-up clean

install:
	pip install -r requirements.txt

# Run one research query from the CLI, e.g.:
#   make run q="EV charging market in Southeast Asia"
run:
	python scripts/run_cli.py "$(q)"

api:
	uvicorn api.main:app --reload --port 8000

test:
	pytest -v

docker-build:
	docker compose build

docker-up:
	docker compose up

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf data/vectorstore/* data/research.db
