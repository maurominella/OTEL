[← Indice](../../README.md)

# main_06: Application Insights a basso livello

File: [main_06_manual_instrumentation_appInsights low level.py](<../../main_06_manual_instrumentation_appInsights low level.py>)

Stesso scopo di [main_05](../main_05/README.md), ma senza `configure_azure_monitor()`: ogni pezzo dell'SDK viene creato a mano, usando direttamente gli exporter di Azure Monitor.

## Prerequisiti

Gli stessi di [main_05](../main_05/README.md#prerequisiti). Senza connection string l'applicazione non parte.

## Il codice

Gli exporter, che sanno come parlare con Application Insights. La connection string va caricata da `.env` **prima** di crearli:

```python
load_dotenv()  # sets APPLICATIONINSIGHTS_CONNECTION_STRING

exporter = AzureMonitorTraceExporter(
    connection_string=os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")
)

exporter_metrics = AzureMonitorMetricExporter(connection_string=os.environ["APPLICATIONINSIGHTS_CONNECTION_STRING"] )
```

I trace (`provider` → processor → exporter):

```python
provider = TracerProvider()

processor = BatchSpanProcessor(exporter) # this is for App Insights
# processor = BatchSpanProcessor(ConsoleSpanExporter()) # this is for console output

provider.add_span_processor(processor)

trace.set_tracer_provider(provider)
```

Le metriche (`MeterProvider` → reader → exporter):

```python
reader = PeriodicExportingMetricReader(exporter_metrics, export_interval_millis=5000)
metrics.set_meter_provider(MeterProvider(metric_readers=[reader]))
```

A differenza di `main_05`, tutto il lavoro avviene **dentro** lo span:

```python
with tracer.start_as_current_span("roll", kind=trace.SpanKind.INTERNAL) as rollspan: #timer starts here
    result = randint(-2, 2)

    if result == 0: # 20% chance of error
        result = 10/0
    else:
        result = randint(10000, 10010)

    rollspan.set_attribute("roll.value", result)

    # metrics
    roll_counter.add(1, {"roll.value": result})
```

## Esecuzione

Il nome del file contiene uno spazio, quindi va racchiuso tra virgolette. Dalla radice del repository:

```bash
uv run python "main_06_manual_instrumentation_appInsights low level.py"
```

```bash
curl "http://localhost:8080/rolldice"
```

Per vedere gli span sul terminale invece che su Application Insights, scambiare le due righe `processor = ...`. La connection string serve comunque, per le metriche.

## Cosa arriva in Application Insights

| Tabella | Contenuto |
|---|---|
| `dependencies` | lo span `roll`; in caso di errore con `success = False` |
| `exceptions` | la `ZeroDivisionError`, **collegata allo span** che l'ha generata |
| `customMetrics` | la metrica `dice.rolls`, inviata ogni 5 secondi |
| `requests` | niente: Flask non è strumentato |
| `traces` | niente: non è configurato l'invio dei log |

## Confronto con main_05

| | main_05 (distro) | main_06 (basso livello) |
|---|---|---|
| Configurazione | una chiamata | ogni componente a mano |
| Trace e metriche | sì | sì |
| Log | sì | no |
| Contatori di prestazioni | sì | no |
| Controllo sul comportamento | tramite parametri | completo |
| Righe di Flask nel terminale | no | sì |

La differenza nella gestione degli errori dipende dalla posizione dello span, non dal livello di configurazione: qui l'errore avviene dentro il blocco `with`, che registra automaticamente l'eccezione. Lo span fallito non ha però `roll.value`, e il lancio non viene contato nella metrica.
