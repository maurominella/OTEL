[← Indice](../../README.md)

# main_07: log e trace con monitoring_appinsights

File: [main_07_logs_traces_appInsights.py](../../main_07_logs_traces_appInsights.py)

Il caso minimo completo: i **log** di [main_02](../main_02/README.md) e i **trace** di [main_03](../main_03/README.md), con tutta la configurazione nel modulo [monitoring_appinsights.py](../../monitoring_appinsights.py). È il modello da copiare in una nuova applicazione.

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

L'applicazione non contiene nulla di specifico di Application Insights, a parte l'import.

## Riutilizzo in una nuova applicazione

1. Copiare `monitoring_appinsights.py`.
2. Aggiungere le dipendenze: `uv add azure-monitor-opentelemetry python-dotenv`.
3. Importare `logger` come prima istruzione.
4. Definire in `.env` la connection string e il nome dell'applicazione.

## Prerequisiti

Quelli di [main_05](../main_05/README.md#prerequisiti), con due differenze:

- il modulo carica `.env` da solo;
- la connection string è facoltativa: senza, l'applicazione parte, i log vanno solo sulla console (ogni messaggio compare due volte) e gli span vengono scartati.

Il file `.env`:

```text
APPLICATIONINSIGHTS_CONNECTION_STRING="<connection-string>"
OTEL_SERVICE_NAME="diceroller"
```

`OTEL_SERVICE_NAME` è facoltativo e diventa `cloud_RoleName`; se manca, il modulo usa `WEBSITE_SITE_NAME` (definita in Azure App Service) oppure `mcp-server-local`.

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
