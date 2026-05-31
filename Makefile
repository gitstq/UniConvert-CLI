# UniConvert-CLI Makefile
# Provides convenient commands for development and building

.PHONY: help install install-dev test test-cov lint format clean build publish docker-build docker-run

# Default target
help:
	@echo "UniConvert-CLI Development Commands"
	@echo "===================================="
	@echo ""
	@echo "Setup:"
	@echo "  make install       Install package"
	@echo "  make install-dev   Install package with dev dependencies"
	@echo ""
	@echo "Testing:"
	@echo "  make test          Run tests"
	@echo "  make test-cov      Run tests with coverage"
	@echo ""
	@echo "Code Quality:"
	@echo "  make lint          Run linters (flake8, mypy)"
	@echo "  make format        Format code with black"
	@echo ""
	@echo "Building:"
	@echo "  make build         Build package distributions"
	@echo "  make clean         Clean build artifacts"
	@echo ""
	@echo "Publishing:"
	@echo "  make publish       Publish to PyPI (requires credentials)"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-build  Build Docker image"
	@echo "  make docker-run    Run Docker container"
	@echo ""

# Installation
install:
	pip install -e .

install-dev:
	pip install -e ".[dev]"

# Testing
test:
	pytest tests/ -v

test-cov:
	pytest tests/ -v --cov=src/uniconvert --cov-report=html --cov-report=term

# Code quality
lint:
	flake8 src/ tests/
	mypy src/uniconvert/

format:
	black src/ tests/

format-check:
	black --check src/ tests/

# Building
build: clean
	python -m build

clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf htmlcov/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete

# Publishing
publish: build
	twine check dist/*
	twine upload dist/*

publish-test: build
	twine check dist/*
	twine upload --repository testpypi dist/*

# Docker
docker-build:
	docker build -t uniconvert-cli:latest .

docker-run:
	docker run --rm -it -v "$(PWD):/workspace" uniconvert-cli:latest

# Development utilities
run-example:
	@echo "Running example conversions..."
	uniconvert --list-formats

deps-check:
	uniconvert --check-deps

# CI/CD targets for GitHub Actions
ci-test: install-dev test lint

ci-build: clean build
