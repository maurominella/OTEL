[← Indice](../../README.md)

# main_02: logging standard

File: [main_02_standard-logging.py](../../main_02_standard-logging.py)

La stessa app di [main_01](../main_01/README.md), con `print` sostituito dal modulo standard `logging` (`logger.info`). Si esegue e si chiama nello stesso modo.

## Il codice

La configurazione, fatta una sola volta:

```python
import logging

LOG_TO_FILE = False  # True: write logs to app.log; False: write them to the console

logging.basicConfig(level=logging.INFO, filename="app.log" if LOG_TO_FILE else None,
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)
```

L'uso del logger nella route, al posto di `print`:

```python
if player:
    logger.info("%s is rolling the dice: %s", player, result)
else:
    logger.info("Anonymous player is rolling the dice: %s", result)
```

## Destinazione dei log

La costante `LOG_TO_FILE` in cima al file sceglie dove scrivere:

| `LOG_TO_FILE` | Destinazione |
|---|---|
| `False` (predefinito) | Console |
| `True` | `app.log` nella cartella corrente (in aggiunta al contenuto esistente, ignorato da git) |

Cambia solo la configurazione di `basicConfig`: le chiamate a `logger.info` restano identiche.

## Risultato

```text
2026-12-28 13:00:00,000 INFO __main__: Mauro is rolling the dice: 5
```

Rispetto a `print`:

- i segnaposto `%s` vengono sostituiti;
- ogni riga ha data e ora, livello e nome del logger;
- i messaggi si possono filtrare per livello: con `level=logging.WARNING` i messaggi di `logger.info` spariscono;
## Con un punto di raccolta esterno

Come per [main_01](../main_01/README.md#telemetria-senza-modificare-il-codice), si può avviare l'esempio con `opentelemetry-instrument`, senza modificare il codice:

```bash
uv run opentelemetry-instrument --traces_exporter console --logs_exporter console --metrics_exporter none \
  python main_02_standard-logging.py
```

Ora ogni messaggio di `logger.info` compare in console **due volte**, perché il logger root ha due handler:

| Handler | Creato da | Output |
|---|---|---|
| Handler standard | `basicConfig` nel codice | la riga di testo |
| Handler di OpenTelemetry | `opentelemetry-instrument`, dall'esterno | un log record in formato JSON |

```text
2026-12-28 18:34:01,542 INFO main_02_standard-logging: Mauro is rolling the dice: 2
```

```json
{
    "body": "Mauro is rolling the dice: 2",
    "severity_text": "INFO",
    "trace_id": "0x5df30e9de8491d88ced08f59c0b4acc6",
    "span_id": "0xa68cd5c79e57fa27"
}
```

Lo stesso vale per le righe di `werkzeug`, e compare anche lo span `GET /rolldice`.

- **Correlazione:** `trace_id` e `span_id` del log sono quelli dello span `GET /rolldice`: si sa quale richiesta ha prodotto il messaggio, senza aver scritto codice.
- **Livello:** il messaggio viene raccolto perché `basicConfig` imposta il livello `INFO`; con il livello predefinito (`WARNING`) non lo sarebbe.
- **File:** con `LOG_TO_FILE = True` la riga di testo va in `app.log`, mentre il record di OpenTelemetry resta in console.

Vedi anche [Configurare l'SDK: fuori o dentro il codice](../principi/README.md#configurare-lsdk-fuori-o-dentro-il-codice).
