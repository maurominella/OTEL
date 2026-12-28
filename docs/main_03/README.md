[← Indice](../../README.md)

# main_03: trace con strumentazione manuale

File: [main_03_manual-instrumentation_traces.py](../../main_03_manual-instrumentation_traces.py)

La stessa app del dado, che introduce i **trace**. Il codice crea uno span `roll` con l'attributo `roll.value`, ma non dice dove mandarlo. Eseguito con il solo `python`, non mostra quindi alcun trace (vedi [Principi generali](../principi/README.md)).

## Il codice

Si ottiene un tracer:

```python
from opentelemetry import trace

# Acquire a tracer
tracer = trace.get_tracer("diceroller.tracer")
```

Si crea lo span attorno all'operazione da misurare:

```python
def roll():
    # This creates a new span that's the child of the current one
    with tracer.start_as_current_span("roll") as rollspan:
        res = randint(1, 6)
        rollspan.set_attribute("roll.value", res)
        return res
```

Lo span inizia entrando nel blocco `with` e termina all'uscita; `set_attribute` gli aggiunge un'informazione propria dell'applicazione.

## Trace sulla console

Dalla radice del repository:

```bash
uv run opentelemetry-instrument --traces_exporter console --metrics_exporter none --logs_exporter none \
  python main_03_manual-instrumentation_traces.py
```

Chiamare `curl http://localhost:8080/rolldice`. Dopo qualche secondo nel terminale del server compaiono due span in formato JSON con lo stesso `trace_id`:

| Span | Creato da | Contenuto |
|---|---|---|
| `GET /rolldice` | strumentazione automatica di Flask | metodo HTTP, URL, status code |
| `roll` (figlio) | il codice dell'applicazione | `roll.value` |

Il messaggio `Configuration of azure_monitor_opentelemetry_configurator not loaded` si può ignorare.

## Trace su Application Insights

Il codice non cambia, cambia solo l'exporter. Sulla scelta tra codice e avvio vedi [Dove specificare la destinazione](../principi/README.md#dove-specificare-la-destinazione).

**Prerequisito:** il file `.env` nella radice del repository deve contenere la connection string della risorsa Application Insights (si trova nella pagina **Overview** della risorsa nel portale Azure). Contiene la chiave di strumentazione, quindi `.env` non va mai aggiunto a git:

```text
APPLICATIONINSIGHTS_CONNECTION_STRING="<connection-string>"
```

`opentelemetry-instrument` non legge `.env` da solo, quindi lo carica `uv`:

```bash
uv run --env-file .env opentelemetry-instrument \
  --traces_exporter azure_monitor_opentelemetry_exporter --metrics_exporter none --logs_exporter none \
  python main_03_manual-instrumentation_traces.py
```

Dopo qualche minuto, in **Logs** di Application Insights:

| Span | Tabella | Note |
|---|---|---|
| `GET /rolldice` | `requests` | richiesta ricevuta |
| `roll` | `dependencies` | tipo `InProc`, con `roll.value` in `customDimensions` |

`InProc` indica un'operazione interna all'applicazione, senza chiamate a servizi esterni.

Le due righe hanno lo stesso `operation_Id` (il `trace_id`). L'applicazione compare come `unknown_service`: per darle un nome, impostare `OTEL_SERVICE_NAME` (anche nel file `.env`).

## Alternativa: configurazione nel codice

Invece di usare `opentelemetry-instrument`, l'applicazione può creare da sé il `TracerProvider`, prima di usare il tracer:

```python
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
trace.set_tracer_provider(provider)
```

In questo caso si avvia con il solo `python` (o con il debugger), ma viene prodotto solo lo span `roll`.

Per tenere la configurazione fuori dal file dell'applicazione, vedi [Modulo di configurazione separato](../principi/README.md#modulo-di-configurazione-separato).
