.PHONY: help venv install dev-python check-versions lint test test-firmware test-hil test-site test-all \
        build-firmware build-firmware-all check-firmware build smoke-wheel docs-api serve-site clean

PYTHON ?= python3
VENV ?= python/.venv
VENV_PYTHON = $(VENV)/bin/python
VENV_PIP = $(VENV)/bin/pip
ENV ?= pro_micro_hid
FIRMWARE_ENVS = leonardo leonardo_hid pro_micro pro_micro_hid pro_micro_hid_esp32 pro_micro_hid_trq

help:
	@echo "RubberOtter Hardware & Python SDK Management"
	@echo ""
	@echo "Available commands:"
	@echo "  make install            - Create venv and install Python package with [dev] extras"
	@echo "  make dev-python         - Install Python package in editable mode with [dev] extras"
	@echo "  make check-versions     - Verify version single source of truth across metadata & docs"
	@echo "  make lint               - Run Ruff (Python) and clang-format (C++ firmware) checks"
	@echo "  make test               - Run Python SDK/CLI/Web/MCP/Simulator unit tests"
	@echo "  make test-firmware      - Run PlatformIO host-side native Unity tests"
	@echo "  make test-hil           - Run HIL smoke test suite in VirtualRubberOtter simulator mode"
	@echo "  make test-site          - Run automated Node tests for site/ Web Serial flasher"
	@echo "  make test-all           - Run lint, Python tests, firmware tests, HIL, and site tests"
	@echo "  make docs-api           - Regenerate versioned docs/api-reference.md"
	@echo "  make build-firmware     - Compile PlatformIO firmware (override with ENV=<env>)"
	@echo "  make build-firmware-all - Compile all 6 CI firmware environments"
	@echo "  make check-firmware     - Run PlatformIO cppcheck static analysis gate (ENV=$(ENV))"
	@echo "  make build              - Build Python sdist/wheel and PlatformIO firmware"
	@echo "  make smoke-wheel        - Build wheel and smoke-test core + [web] install in a clean venv"
	@echo "  make serve-site         - Serve Web Serial flasher site/ on http://127.0.0.1:8080"
	@echo "  make clean              - Remove build artifacts, caches, and temporary outputs"

venv:
	@if [ ! -d "$(VENV)" ]; then \
		$(PYTHON) -m venv $(VENV); \
	fi

install: venv
	$(VENV_PIP) install --upgrade pip setuptools wheel
	$(VENV_PIP) install -e "./python[dev]"

dev-python: venv
	$(VENV_PIP) install -e "./python[dev]"

check-versions: venv
	$(VENV_PYTHON) scripts/check_version_sync.py

lint:
	@if command -v ruff >/dev/null 2>&1; then \
		cd python && ruff check .; \
	elif [ -x "$(VENV)/bin/ruff" ]; then \
		cd python && .venv/bin/ruff check .; \
	else \
		echo "ruff not found. Run 'make install' first."; exit 1; \
	fi
	@if command -v clang-format >/dev/null 2>&1; then \
		clang-format --dry-run --Werror firmware/src/*.cpp firmware/src/*.h; \
	else \
		echo "clang-format not found. Skipping C++ format check."; \
	fi

test: venv
	$(VENV_PYTHON) -m unittest discover -s python/tests -p "test_*.py"

test-firmware:
	cd firmware && platformio test -e native

test-hil: venv
	$(VENV_PYTHON) scripts/hil_smoke.py --simulate

test-site:
	node --test site/tests/flasher.test.mjs

docs-api: venv
	$(VENV_PYTHON) scripts/generate_api_docs.py

test-all: check-versions lint test test-firmware test-hil test-site

build-firmware:
	cd firmware && platformio run -e $(ENV)

build-firmware-all:
	@cd firmware && for e in $(FIRMWARE_ENVS); do \
		echo "=== Building $$e ==="; \
		platformio run -e $$e || exit 1; \
	done

check-firmware:
	cd firmware && platformio check -e $(ENV) --pattern="src/**" --fail-on-defect=high --fail-on-defect=medium

build: venv
	$(VENV_PYTHON) -m pip install -q build twine
	cd python && ../$(VENV_PYTHON) -m build
	@if command -v platformio >/dev/null 2>&1; then \
		cd firmware && platformio run -e $(ENV); \
	else \
		echo "PlatformIO CLI not found. Skipping firmware build."; \
	fi

smoke-wheel: venv
	@printf '%s\n' \
		'import glob, os, shutil, subprocess, sys, tempfile, venv' \
		'py_dir = os.path.abspath("python")' \
		'dist_dir = os.path.join(py_dir, "dist")' \
		'shutil.rmtree(dist_dir, ignore_errors=True)' \
		'subprocess.check_call([sys.executable, "-m", "build", "--wheel", "--no-isolation"], cwd=py_dir)' \
		'wheel = glob.glob(os.path.join(dist_dir, "*.whl"))[0]' \
		'with tempfile.TemporaryDirectory() as tmp:' \
		'    venv.create(tmp, with_pip=True)' \
		'    py = os.path.join(tmp, "bin", "python")' \
		'    cli = os.path.join(tmp, "bin", "rubberotter")' \
		'    subprocess.check_call([py, "-m", "pip", "install", "-q", "--no-cache-dir", wheel], cwd=tmp)' \
		'    subprocess.check_call([py, "-c", "import rubberotter; from rubberotter import VirtualRubberOtter; VirtualRubberOtter()"], cwd=tmp)' \
		'    subprocess.check_call([cli, "doctor", "--simulate", "--ping"], cwd=tmp)' \
		'    subprocess.check_call([py, "-m", "pip", "install", "-q", "--no-cache-dir", f"{wheel}[web]"], cwd=tmp)' \
		'    subprocess.check_call([py, "-c", "from rubberotter.web import create_app; create_app(api_token=\"smoke\")"], cwd=tmp)' \
		'shutil.rmtree(dist_dir, ignore_errors=True)' \
		'print("Clean-environment wheel smoke test PASSED.")' \
	| $(VENV_PYTHON) -

serve-site:
	$(PYTHON) -m http.server 8080 --directory site

clean:
	rm -rf dist python/build python/dist python/*.egg-info python/.ruff_cache firmware/.pio/build release-assets
