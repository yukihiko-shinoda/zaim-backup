# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

This project uses [Invoke](https://www.pyinvoke.org/) via `uv run invoke` for all common tasks.

```bash
# Install dependencies
uv sync

# Linting
uv run invoke lint          # Fast linting (xenon, ruff, bandit, dodgy, flake8, pydocstyle)
uv run invoke lint.deep     # Slow/detailed linting (mypy, pylint, semgrep)
uv run invoke lint.mypy     # Type checking only
uv run invoke lint.ruff     # Ruff only

# Formatting
uv run invoke style         # Format with docformatter and Ruff

# Tests
uv run invoke test          # Fast tests (excludes @pytest.mark.slow)
uv run invoke test.all      # All tests
uv run invoke test.cov      # Tests with coverage report

# Run a single test
uv run pytest tests/path/to/test_file.py::TestClass::test_method

# Run the backup
uv run python -m zaimbackup.zaim.website.backup <start_year>
```

## Architecture

The project backs up every money record of Zaim (Japanese personal finance app) by scraping the Zaim website with
Playwright, since the public Zaim API was discontinued on 2026-12-07.

### Package structure (`zaimbackup/`)

- **[paths.py](zaimbackup/paths.py)** — `DIRECTORY_BACKUP` (`~/datasets/zaim-backup/`) and `DIRECTORY_WEBSITE` (its `website/`), kept outside the repository so that Claude Code's managed-settings deny rule on `~/datasets` covers them
- **[zaim/website/](zaimbackup/zaim/website/)** — the backup. It saves the raw JSON (`years/<year>.json`, `receipts/<id>.json`), which keeps every ID, and derives `money.csv` in the Zaim CSV format shared by its download and upload ([zaim_csv.py](zaimbackup/zaim/website/zaim_csv.py))

### Configuration

`WebsiteConfig.load()` in [zaim/website/config.py](zaimbackup/zaim/website/config.py) reads the website credentials (`user_id`, `password`, `totp_secret`) only from the three `zaim_website_*` Docker secrets defined in [.devcontainer/compose.yaml](.devcontainer/compose.yaml).

### Tooling notes

- `mypy` runs in strict mode
- `ruff` uses `select = ["ALL"]` with a small ignore list; `isort` is set to `force-single-line`
- `flake8` uses `flake8-bugbear` B950 for line length instead of E501
- `docformatter` runs automatically on save (VS Code RunOnSave extension)
- Dev environment is the devcontainer defined in [.devcontainer/compose.yaml](.devcontainer/compose.yaml) (prebuilt image, no local Dockerfile). On startup, `op inject` (1Password CLI) renders `.devcontainer/.env.op` into `.devcontainer/.env`, which compose turns into Docker secrets; the `.env` is deleted after attach. [.devcontainer/.env.dist](.devcontainer/.env.dist) lists the expected variables
