.PHONY: demo test seed build clean

demo: seed
	docker-compose up --build

seed:
	cd backend && .venv/bin/python ../scripts/seed_wiki.py

test:
	cd backend && pytest tests/ -v

build:
	docker-compose build

clean:
	docker-compose down -v
	rm -rf backend/data/wiki backend/data/reports backend/data/runs backend/data/raw/tavily
