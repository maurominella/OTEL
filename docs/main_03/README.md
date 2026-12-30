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

### Alternativa: export su console scritto nel codice

Invece di `opentelemetry-instrument ... --traces_exporter console`, l'applicazione può creare da sé il `TracerProvider`, prima di usare il tracer. Riguarda **solo la console**:

```python
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
trace.set_tracer_provider(provider)
```

Si avvia con il solo `python` (o con il debugger). Non è però del tutto equivalente: queste righe sostituiscono l'exporter, non la strumentazione automatica, quindi viene prodotto **solo lo span `roll`**. Per avere anche `GET /rolldice` vanno aggiunte, dopo la creazione di `app`:

```python
from opentelemetry.instrumentation.flask import FlaskInstrumentor

FlaskInstrumentor().instrument_app(app)
```

## Trace su Application Insights

Il codice non cambia, cambia solo l'exporter. Sulla scelta tra codice e avvio vedi [Dove specificare la destinazione](../principi/README.md#dove-specificare-la-destinazione). Per configurare Application Insights nel codice anziché dal comando, vedi [main_05](../main_05/README.md) e [main_07](../main_07/README.md).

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

Con `--logs_exporter none` il terminale sembra fermo (mancano le righe `Running on ...` e quelle delle richieste), ma l'applicazione è in ascolto: chiamare `curl http://localhost:8080/rolldice`.

### Alternativa: export su Application Insights scritto nel codice

Invece di `opentelemetry-instrument ... --traces_exporter azure_monitor_opentelemetry_exporter`, la configurazione si scrive nel codice. Si avvia con il solo `python` (o con il debugger), e qui `load_dotenv()` funziona, perché viene eseguito prima di configurare l'SDK.

#### Versione consigliata: `configure_azure_monitor()`

Da mettere **in cima al file**:

```python
from dotenv import load_dotenv
from azure.monitor.opentelemetry import configure_azure_monitor

load_dotenv()  # sets APPLICATIONINSIGHTS_CONNECTION_STRING
configure_azure_monitor()

from flask import Flask  # must come after configure_azure_monitor()
```

La [distro](../principi/README.md#parti-generiche-e-parti-specifiche-di-una-piattaforma) crea da sé provider, exporter e processor, e strumenta Flask: arrivano sia `roll` sia `GET /rolldice`, oltre a log e metriche.

La posizione conta: se la chiamata segue `from flask import Flask`, arriva **solo `roll`** (è il caso di [main_05](../main_05/README.md#limiti-di-questo-esempio)).

#### Equivalente a basso livello

È l'equivalente, riga per riga, della versione per la console: si crea a mano il `TracerProvider`, prima di usare il tracer.

```python
from dotenv import load_dotenv
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter

load_dotenv()  # sets APPLICATIONINSIGHTS_CONNECTION_STRING

provider = TracerProvider()
provider.add_span_processor(BatchSpanProcessor(AzureMonitorTraceExporter()))
trace.set_tracer_provider(provider)
```

Come per la console, viene prodotto solo lo span `roll`; per avere anche la richiesta in `requests` vanno aggiunte le stesse due righe di `FlaskInstrumentor`.

Differenze rispetto alla versione per la console:

| | Console | Application Insights |
|---|---|---|
| Exporter | `ConsoleSpanExporter` (generico) | `AzureMonitorTraceExporter` (specifico di Azure) |
| Processor | `SimpleSpanProcessor`: esporta ogni span appena termina | `BatchSpanProcessor`: invia gli span a gruppi, senza rallentare le richieste |
| Configurazione richiesta | nessuna | connection string; senza, l'applicazione non parte |
| Dove si vedono gli span | nel terminale, subito | nel portale, dopo qualche minuto |

Il resto (`set_tracer_provider`, `get_tracer` e gli span) è identico.

#### Confronto tra le due versioni

| | `configure_azure_monitor()` | A basso livello |
|---|---|---|
| Span `roll` | sì | sì |
| Richiesta `GET /rolldice` | sì, automatica | solo con `FlaskInstrumentor` |
| Log e metriche | sì | no |
| Controllo sui singoli componenti | tramite parametri | completo |
| Esempio completo | [main_05](../main_05/README.md) | [main_06](../main_06/README.md) |

### Perché non basta `load_dotenv()`

Aggiungere solo `load_dotenv()` al file non sostituisce `uv run --env-file .env`: `opentelemetry-instrument` configura l'SDK **prima** di eseguire il codice dell'applicazione. L'exporter non trova la connection string, compare `Failed to auto initialize OpenTelemetry` e l'applicazione funziona senza inviare nulla.

| Obiettivo | Soluzione |
|---|---|
| Comando più corto, stesso codice | `export UV_ENV_FILE=.env` una volta nel terminale, poi `uv run opentelemetry-instrument ...` |
| Caricare `.env` dal codice | configurare anche l'SDK nel codice, **dopo** `load_dotenv()`, senza `opentelemetry-instrument`: è quello che fa [main_07](../main_07/README.md) |

### Dove trovare i trace

Dopo qualche minuto, in **Logs** di Application Insights. **Non** nella tabella `traces`, che contiene i log (vedi [Nomi in Application Insights](../principi/README.md#nomi-in-application-insights)):

| Span | Tabella | Note |
|---|---|---|
| `GET /rolldice` | `requests` | richiesta ricevuta |
| `roll` | `dependencies` | tipo `InProc`, con `roll.value` in `customDimensions` |

`InProc` indica un'operazione interna all'applicazione, senza chiamate a servizi esterni.

Le due righe hanno lo stesso `operation_Id` (il `trace_id`). L'applicazione compare come `unknown_service`: per darle un nome, impostare `OTEL_SERVICE_NAME` (anche nel file `.env`).

Per vedere l'albero richiesta → `roll`: **Investigate → Search**, poi un clic su `GET /rolldice`.

### Query KQL sui trace

In **Logs** (se non compare l'editor delle query, passare da **Simple mode** a **KQL mode**).

Tutti gli span, con le relazioni padre-figlio:

```kql
union requests, dependencies
| where timestamp > ago(1h)
| project timestamp, itemType, name, duration, operation_Id, operation_ParentId, id
| order by timestamp desc
```

Ogni richiesta unita al suo span `roll`, con il valore uscito e le durate in millisecondi:

```kql
requests
| where timestamp > ago(1h) and name == "GET /rolldice"
| join kind=inner (dependencies | where name == "roll") on operation_Id
| project timestamp, operation_Id, resultCode, requestMs = duration, spanMs = duration1,
          rollValue = toint(customDimensions1["roll.value"])
| order by timestamp desc
```

Quante volte è uscito ogni valore:

```kql
dependencies
| where timestamp > ago(1h) and name == "roll"
| summarize rolls = count() by rollValue = toint(customDimensions["roll.value"])
| order by rollValue asc
```

### Se non compare nulla

- La tabella è `requests` o `dependencies`, non `traces`.
- La risorsa aperta nel portale è quella della connection string.
- È stata chiamata `/rolldice`: senza richieste non viene generato nulla.
- L'intervallo di tempo è corretto e sono passati alcuni minuti.
