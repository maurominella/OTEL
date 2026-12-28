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
- poiché `basicConfig` configura il logger root, anche i log delle richieste di Flask (`werkzeug`) usano lo stesso formato e la stessa destinazione.
