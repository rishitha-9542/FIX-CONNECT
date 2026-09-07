# FIXCONNECT Platform Automation Makefile
.PHONY: help install build run test lint clean docker-build docker-up docker-down

PYTHON ?= python
PIP ?= pip
PYTEST ?= pytest

help:
	@echo "FixConnect Platform Automation Commands:"
	@echo "  make install       Install all Python and Node dependencies"
	@echo "  make build         Compile and bundle static assets"
	@echo "  make run           Launch local development server on port 5000"
	@echo "  make test          Execute complete test suite"
	@echo "  make lint          Run code format and syntax checks"
	@echo "  make docker-build  Build production Docker container image"
	@echo "  make docker-up     Start multi-container app and MySQL stack"
	@echo "  make docker-down   Stop and clean docker containers"
	@echo "  make clean         Remove cache files and build artifacts"

install:
	$(PIP) install -r requirements.txt
	@if [ -f package.json ]; then npm install; fi

build:
	@echo "Building FixConnect production assets..."
	node scripts/build.js
	@echo "Build completed successfully."

run:
	$(PYTHON) app.py

test:
	$(PYTEST) tests/ -v

lint:
	@echo "Checking codebase syntax and compliance..."
	$(PYTHON) -m py_compile backend/app.py
	@echo "Syntax verification passed."

docker-build:
	docker build -t fixconnect:latest .

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache dist build
