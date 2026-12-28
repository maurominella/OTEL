# OTEL

OpenTelemetry logging samples, with a focus on Microsoft Foundry. The goal is to reuse them to quickly add logging to a new application.

## Contents

- [Environment setup](#environment-setup)
- [Files](#files)

## Environment setup

No `requirements.txt` is needed. The environment is fully described by:

| File | Purpose |
|---|---|
| `.python-version` | Python version to use (3.13) |
| `pyproject.toml` | Direct dependencies |
| `uv.lock` | Exact versions of all packages |

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. From the repository root, create the environment:

   ```bash
   uv sync --locked
   ```

   This creates `.venv` with the locked packages, downloading Python 3.13 if needed.

3. Activate it (or prefix your commands with `uv run`):

   ```bash
   source .venv/bin/activate      # Linux / macOS
   .venv\Scripts\activate         # Windows
   ```

4. Only for Application Insights: create a `.env` file (ignored by git) in the repository root:

   ```text
   APPLICATIONINSIGHTS_CONNECTION_STRING="<your-connection-string>"
   ```

   `monitoring.py` loads it automatically. For scripts that don't import it, use `uv run --env-file .env ...`.

To add a dependency, run `uv add <package>`. If a tool requires a `requirements.txt`, generate it instead of maintaining it by hand:

```bash
uv export --no-hashes -o requirements.txt
```

## Files

Samples are numbered by increasing complexity. Each one is documented here as it gets reviewed.

| File | What it does |
|---|---|
| `main_01_no-instrumentation.py` | _To be reviewed_ |
| `main_02_standard-logging.py` | _To be reviewed_ |
| `main_03_manual-instrumentation_traces.py` | _To be reviewed_ |
| `main_04_manual-instrumentation_metrics.py` | _To be reviewed_ |
| `main_05_manual_instrumentation_appInsights.py` | _To be reviewed_ |
| `main_06_manual_instrumentation_appInsights low level.py` | _To be reviewed_ |
| `monitoring.py` | _To be reviewed_ |
| `foundry_observability.md` | _To be reviewed_ |
| `foundry_observability_IT.md` | _To be reviewed_ |
