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
uv run python backup.py

# Run the account mover
uv run python move.py
```

## Architecture

The project is a Zaim (Japanese personal finance app) backup and data manipulation tool. It has two entry points:

- **[backup.py](backup.py)** — Fetches all money transactions via the Zaim API and saves them to `~/datasets/zaim-backup/money.csv`, along with the master data needed to resolve their IDs (kept outside the repository so that Claude Code's managed-settings deny rule on `~/datasets` covers them)
- **[move.py](move.py)** — Moves money entries from one account to another (used for migrating manually-entered records to API-connected account records)

### Package structure (`zaimbackup/`)

- **[config.py](zaimbackup/config.py)** — `Config` / `ApiConfig` frozen dataclasses; `Config.load()` picks the first existing `ConfigSource` subclass (`DockerSecrets`, then `ConfigYml`)
- **[backup.py](zaimbackup/backup.py)** — `main()` for the CSV backup flow
- **[move.py](zaimbackup/move.py)** — `Move` orchestrator + `AbstractMove` subclasses (`MoveTransfer`, `MovePayment`, `MoveIncome`) that handle the three Zaim transaction modes
- **[zaim/api/\_\_init\_\_.py](zaimbackup/zaim/api/__init__.py)** — `ZaimApi` subclass of `pyzaim.ZaimAPI` that adds proper typing and lazy OAuth session initialization
- **[zaim/api/cache.py](zaimbackup/zaim/api/cache.py)** — `ZaimCache` caches API responses to `.cache_zaim_api/` (CSV for money, YAML for categories/genres/accounts) to avoid repeated API calls
- **[zaim/api/joiner.py](zaimbackup/zaim/api/joiner.py)** — `Joiner` resolves foreign-key IDs in raw `MoneyTypeDef` records into nested objects, producing `Money` dataclass instances
- **[zaim/api/models/](zaimbackup/zaim/api/models/)** — `TypedDict` and `dataclass` models for money, category, genre, and account

### Data flow

```
ZaimApi (pyzaim wrapper)
  → ZaimCache (caches to .cache_zaim_api/)
    → Joiner (joins IDs → objects, yields Money dataclasses)
      → Move / save_as_csv
```

### Configuration

`Config.load()` reads the OAuth1 keys for the Zaim API, move.py's two account IDs, and the Zaim website credentials from either of the following sources, in this order:

1. Docker secrets under `/run/secrets/` — used only when all five API secrets exist, so values from the two sources are never mixed; the account ID secrets and the three website secrets are optional, and the website credentials are read only from Docker secrets
2. `config.yml` at the project root (template: [config.yml.dist](config.yml.dist))

The Docker secret names follow [.devcontainer/compose.yaml](.devcontainer/compose.yaml) and are mapped to `ApiConfig` fields by `FILE_NAMES_API` in [config.py](zaimbackup/config.py); note `zaim_api_customer_*` maps to `consumer_*`. Callers pass the API keys as `ZaimApi(**asdict(config.api))`.

To obtain an access token for the first time, run `python -m zaimbackup.zaim.api.access_token`.

### Tooling notes

- `mypy` runs in strict mode
- `ruff` uses `select = ["ALL"]` with a small ignore list; `isort` is set to `force-single-line`
- `flake8` uses `flake8-bugbear` B950 for line length instead of E501
- `docformatter` runs automatically on save (VS Code RunOnSave extension)
- Dev environment is the devcontainer defined in [.devcontainer/compose.yaml](.devcontainer/compose.yaml) (prebuilt image, no local Dockerfile). On startup, `op inject` (1Password CLI) renders `.devcontainer/.env.op` into `.devcontainer/.env`, which compose turns into Docker secrets; the `.env` is deleted after attach. [.devcontainer/.env.dist](.devcontainer/.env.dist) lists the expected variables
