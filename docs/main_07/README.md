[← Indice](../../README.md)

# main_07: log e trace con monitoring_appinsights

File: [main_07_logs_traces_appInsights.py](../../main_07_logs_traces_appInsights.py)

## Perché questo esempio

Negli esempi precedenti la configurazione verso Application Insights è mescolata al codice dell'applicazione. Qui **separiamo in un file dedicato tutto ciò che è specifico del receiver esterno**: [monitoring_appinsights.py](../../monitoring_appinsights.py). Al codice dell'applicazione restano solo due compiti:

1. **caricare il modulo**, che configura l'invio ad Application Insights;
2. **prendere il `logger`** che il modulo mette a disposizione.

Cosa succede, in ordine:

**Passo 1.** L'applicazione importa il modulo:

```python
from monitoring_appinsights import logger
```

**Passo 2.** Quell'`import` esegue, una sola volta, il codice di `monitoring_appinsights.py`, che:

- carica `.env`;
- configura Azure Monitor (exporter e strumentazione di Flask);
- prepara il `logger`.

**Passo 3.** A configurazione avvenuta, l'applicazione usa il `logger` ricevuto e chiede un tracer a OpenTelemetry:

```python
tracer = trace.get_tracer("diceroller.tracer")  # generic OpenTelemetry API
logger.info("%s is rolling the dice: %s", player, result)  # logger from the module
```

È il caso minimo completo, con i **log** di [main_02](../main_02/README.md) e i **trace** di [main_03](../main_03/README.md): il modello da copiare in una nuova applicazione. Per usare un altro receiver si scrive un modulo analogo e si cambia la riga di `import`.

## Il modulo fornisce anche il tracer?

**No, fornisce solo il `logger`.** Il modulo configura però il `TracerProvider` globale, quindi l'applicazione ottiene il tracer con l'API generica di OpenTelemetry, già collegato ad Application Insights:

```python
from opentelemetry import trace

tracer = trace.get_tracer("diceroller.tracer")
```

| Oggetto | Da dove si prende | Perché |
|---|---|---|
| `logger` | dal modulo | è personalizzato: livello `INFO`, attributo `log_source = "app"`, output su console |
| `tracer` | da `trace.get_tracer()` | non richiede personalizzazioni: basta il provider globale |

- Un logger creato dall'applicazione con `logging.getLogger("myapp")` resterebbe al livello `WARNING`: i suoi messaggi `info` andrebbero persi.
- Senza connection string il tracer funziona senza errori, ma gli span vengono scartati.
- Lo span della richiesta HTTP non richiede alcun tracer: lo crea la strumentazione di Flask attivata dal modulo.

## Il codice

Il modulo va importato per primo, prima di Flask (vedi [Modulo di configurazione separato](../principi/README.md#modulo-di-configurazione-separato)):

```python
from monitoring_appinsights import logger  # must come before "from flask import Flask"

from random import randint

from flask import Flask, request
from opentelemetry import trace

tracer = trace.get_tracer("diceroller.tracer")
```

Il log nella route e lo span attorno al lancio:

```python
@app.route("/rolldice")
def roll_dice():
    player = request.args.get("player", default="Anonymous player", type=str)
    result = roll()
    logger.info("%s is rolling the dice: %s", player, result)
    return str(result)


def roll():
    # Child span of the request span created by the Flask instrumentation
    with tracer.start_as_current_span("roll") as rollspan:
        result = randint(1, 6)
        rollspan.set_attribute("roll.value", result)
        return result
```

L'applicazione non contiene nulla di specifico di Application Insights, a parte la riga di `import`.

## Riutilizzo in una nuova applicazione

1. Copiare `monitoring_appinsights.py`.
2. Aggiungere le dipendenze: `uv add azure-monitor-opentelemetry python-dotenv`.
3. Importare `logger` come prima istruzione.
4. Definire in `.env` la connection string e il nome dell'applicazione.

## Prerequisiti

Quelli di [main_05](../main_05/README.md#prerequisiti), con una differenza (`.env` viene caricato dal modulo):

- la connection string è facoltativa: senza, l'applicazione parte, i log vanno solo sulla console (ogni messaggio compare due volte) e gli span vengono scartati.

Il file `.env`:

```text
APPLICATIONINSIGHTS_CONNECTION_STRING="<connection-string>"
OTEL_SERVICE_NAME="diceroller"
```

`OTEL_SERVICE_NAME` è facoltativo e diventa `cloud_RoleName`; se manca, il modulo usa `WEBSITE_SITE_NAME` (definita in Azure App Service) oppure `unnamed-app`.

## Esecuzione

Dalla radice del repository:

```bash
uv run python main_07_logs_traces_appInsights.py
```

```bash
curl "http://localhost:8080/rolldice?player=Mauro"
```

Con la connection string, oltre alle righe di avvio di Flask il terminale mostra solo i messaggi del `logger`:

```text
Azure Monitor is active.
Mauro is rolling the dice: 2
```

## Console e Application Insights insieme

I messaggi di `logger.info` non vanno in console *invece* che in Application Insights: vanno **in entrambi**.

| Destinazione | Chi la configura | Visibilità |
|---|---|---|
| Console | lo `StreamHandler` aggiunto al `logger` da `monitoring_appinsights.py` | immediata |
| Application Insights | `configure_azure_monitor()`, chiamata dal modulo | l'invio è silenzioso; i dati compaiono dopo qualche minuto |

Vedere il messaggio nel terminale non dice quindi se è stato inviato. Per verificarlo, in **Logs**:

```kql
traces
| where timestamp > ago(1h) and customDimensions.log_source == "app"
| project timestamp, message, cloud_RoleName, operation_Id
| order by timestamp desc
```

Se l'applicazione non si trova per nome, controllare `cloud_RoleName`: senza `OTEL_SERVICE_NAME` (e fuori da Azure App Service) il valore predefinito è `unnamed-app`.

## Cosa arriva in Application Insights

| Tabella | Contenuto |
|---|---|
| `requests` | `GET /rolldice` |
| `dependencies` | lo span `roll`, figlio della richiesta |
| `traces` | il messaggio di `logger.info`, con `customDimensions.log_source = "app"` |
| `traces` | anche le righe di log di Flask (`werkzeug`) |
| `customMetrics`, `performanceCounters` | metriche raccolte in automatico |

La richiesta, lo span e il messaggio del `logger` hanno lo **stesso `operation_Id`**. Per vederli insieme (sostituire il nome con il proprio):

```kql
union requests, dependencies, traces
| where cloud_RoleName == "diceroller"
| order by timestamp desc
| project timestamp, itemType, name, message, operation_Id, customDimensions
```

Le righe di `werkzeug` non sono correlate, perché vengono scritte fuori dalla richiesta tracciata.

Non avviare questo esempio con `opentelemetry-instrument`: la configurazione è già nel modulo.
