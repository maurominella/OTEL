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
| [`main_01_no-instrumentation.py`](#main_01_no-instrumentationpy) | Baseline Flask app without logging or telemetry |
| [`main_02_standard-logging.py`](#main_02_standard-loggingpy) | Same app using the standard `logging` module, to console or file |
| [`main_03_manual-instrumentation_traces.py`](#main_03_manual-instrumentation_tracespy) | Manual tracing: creates a custom OpenTelemetry span |
| `main_04_manual-instrumentation_metrics.py` | _To be reviewed_ |
| `main_05_manual_instrumentation_appInsights.py` | _To be reviewed_ |
| `main_06_manual_instrumentation_appInsights low level.py` | _To be reviewed_ |
| `monitoring.py` | _To be reviewed_ |
| `foundry_observability.md` | _To be reviewed_ |
| `foundry_observability_IT.md` | _To be reviewed_ |

### main_01_no-instrumentation.py

The starting point for the next samples: a web app with a `/rolldice` route (optional `player` parameter) returning a random number from 1 to 6. It only uses `print`.

Run it with:

```bash
uv run python main_01_no-instrumentation.py
```

Then, from another terminal:

```bash
curl "http://localhost:8080/rolldice?player=Mauro"
```

**Test result:** `curl` receives the dice value (e.g. `5`) and the server terminal shows:

```text
%s is rolling the dice: %s Mauro 5
```

The `%s` placeholders are printed literally because `print` does not substitute them (`logger` does). There are no levels, timestamps or configurable destinations.

To debug it in VS Code, select the `.venv` interpreter, set a breakpoint in `roll_dice` and run **Python Debugger: Debug Python File**. The breakpoint is hit when a request arrives.

### main_02_standard-logging.py

Same app as `main_01`, with `print` replaced by the standard `logging` module (`logger.info`). It is run and called in the same way.

The `LOG_TO_FILE` constant at the top of the file selects the destination:

| `LOG_TO_FILE` | Destination |
|---|---|
| `False` (default) | Console |
| `True` | `app.log` in the current directory (appended, ignored by git) |

Only the `basicConfig` configuration changes: the `logger.info` calls stay the same.

**Test result:**

```text
2026-12-28 13:00:00,000 INFO __main__: Mauro is rolling the dice: 5
```

Compared to `print`:

- `%s` placeholders are substituted;
- each line has a timestamp, level and logger name;
- messages can be filtered by level: with `level=logging.WARNING` the `logger.info` messages disappear;
- since `basicConfig` configures the root logger, Flask request logs (`werkzeug`) use the same format and destination.

### main_03_manual-instrumentation_traces.py

Same dice app, introducing **traces**. The code creates a `roll` span with the `roll.value` attribute, but it does not say where spans go.

#### How it works

`trace.get_tracer()` uses the process-wide `TracerProvider`. If nobody configures one, spans are silently discarded, so running `python main_03_manual-instrumentation_traces.py` shows no traces. This is similar to `logging`:

| `logging` | OpenTelemetry |
|---|---|
| `logging.getLogger()` | `trace.get_tracer()` |
| `logging.basicConfig()` | `TracerProvider` + exporter |

Here the configuration comes from outside: `opentelemetry-instrument` sets up the `TracerProvider` and then runs the application in the same process.

#### Traces to the console

```bash
uv run opentelemetry-instrument --traces_exporter console --metrics_exporter none --logs_exporter none \
  python main_03_manual-instrumentation_traces.py
```

Call `curl http://localhost:8080/rolldice`. After a few seconds, two JSON spans with the same `trace_id` appear in the server terminal:

| Span | Created by | Content |
|---|---|---|
| `GET /rolldice` | automatic Flask instrumentation | HTTP method, URL, status code |
| `roll` (child) | the application code | `roll.value` |

The message `Configuration of azure_monitor_opentelemetry_configurator not loaded` can be ignored.

#### Traces to Application Insights

The code does not change, only the exporter. `opentelemetry-instrument` does not read `.env` by itself, so `uv` loads it:

```bash
uv run --env-file .env opentelemetry-instrument \
  --traces_exporter azure_monitor_opentelemetry_exporter --metrics_exporter none --logs_exporter none \
  python main_03_manual-instrumentation_traces.py
```

After a few minutes, in Application Insights **Logs**:

| Span | Table | Notes |
|---|---|---|
| `GET /rolldice` | `requests` | incoming request |
| `roll` | `dependencies` | type `InProc`, `roll.value` in `customDimensions` |

Both rows share the same `operation_Id` (the `trace_id`). The application appears as `unknown_service`; set `OTEL_SERVICE_NAME` (also in `.env`) to give it a name.

#### Alternative: configure in code

Instead of `opentelemetry-instrument`, the application can create the `TracerProvider` itself, before using the tracer:

```python
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
trace.set_tracer_provider(provider)
```

It then runs with plain `python` (or the debugger), but only the `roll` span is produced. Use one of the two methods, not both.
