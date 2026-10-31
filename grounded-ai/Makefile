# Makefile for Grounded.ai

# Define Python and pip commands
PYTHON = python3
PIP = pip

# Define the virtual environment directory
VENV_DIR = venv

# Define the requirements file
REQUIREMENTS = requirements.txt

# Default target
.PHONY: all
all: install

# Create a virtual environment
.PHONY: venv
venv:
	$(PYTHON) -m venv $(VENV_DIR)

# Install dependencies
.PHONY: install
install: venv
	$(VENV_DIR)/bin/$(PIP) install -r $(REQUIREMENTS)

# Run the FastAPI application
.PHONY: run
run:
	$(VENV_DIR)/bin/uvicorn src.grounded.api.main:app --host 0.0.0.0 --port 8000 --reload

# Run tests
.PHONY: test
test:
	$(VENV_DIR)/bin/pytest tests/

# Clean up the virtual environment
.PHONY: clean
clean:
	rm -rf $(VENV_DIR)

# Show help
.PHONY: help
help:
	@echo "Makefile commands:"
	@echo "  all       - Install dependencies"
	@echo "  venv      - Create a virtual environment"
	@echo "  install   - Install dependencies"
	@echo "  run       - Run the FastAPI application"
	@echo "  test      - Run tests"
	@echo "  clean     - Clean up the virtual environment"
	@echo "  help      - Show this help message"