# Alvos SDLC do gov-artifact-mcp. Sai diferente de zero em falha.
# Windows sem make: python scripts/sdlc.py <target>

ifeq ($(OS),Windows_NT)
  PYTHON ?= .venv/Scripts/python.exe
  ifeq ($(wildcard $(PYTHON)),)
    PYTHON := python
  endif
else
  PYTHON ?= .venv/bin/python
  ifeq ($(wildcard $(PYTHON)),)
    PYTHON := python3
  endif
endif

SDLC := $(PYTHON) scripts/sdlc.py

.PHONY: build test lint inspect eval rollback-demo test-hooks

build:
	$(SDLC) build

test:
	$(SDLC) test

lint:
	$(SDLC) lint

inspect:
	$(SDLC) inspect

eval:
	$(SDLC) eval

rollback-demo:
	$(SDLC) rollback-demo

test-hooks:
	$(SDLC) test-hooks
