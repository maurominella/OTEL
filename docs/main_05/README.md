[← Indice](../../README.md)

# main_05: trace e metriche su Application Insights

File: [main_05_manual_instrumentation_appInsights.py](../../main_05_manual_instrumentation_appInsights.py)

La stessa app del dado, che invia span e metriche ad Application Insights tramite la **Azure Monitor OpenTelemetry Distro**. Per generare errori, circa una richiesta su cinque provoca una divisione per zero.

## Prerequisiti

| Prerequisito | Dettaglio |
|---|---|
| Ambiente Python | vedi [Predisposizione dell'ambiente](../ambiente/README.md) |
| Risorsa Application Insights | in una sottoscrizione Azure, collegata a un Log Analytics workspace |
| Connection string | nel file `.env` nella radice del repository (si trova nella pagina **Overview** della risorsa) |
| Rete | accesso HTTPS in uscita verso Azure |
| Autenticazione locale | deve essere abilitata sulla risorsa (è l'impostazione predefinita) |
| Lettura dei dati | permesso di lettura sulla risorsa |

```text
APPLICATIONINSIGHTS_CONNECTION_STRING="<connection-string>"
```

- Senza connection string l'applicazione **non parte** (`ValueError: Instrumentation key cannot be none or empty`).
- Se sulla risorsa l'autenticazione locale è disabilitata, la sola connection string non basta: servono una credenziale Microsoft Entra ID e il ruolo **Monitoring Metrics Publisher**. Questo esempio non lo gestisce.
- Non servono collector, agenti o chiavi di OpenTelemetry.

## Il codice

Si carica il file `.env`, poi una sola chiamata configura l'SDK per trace, metriche e log:

```python
load_dotenv()  # sets APPLICATIONINSIGHTS_CONNECTION_STRING

# ---- OTEL / App Insights (OK here)
configure_azure_monitor()
```

Poi si usano le stesse API di [main_03](../main_03/README.md) e [main_04](../main_04/README.md):

```python
# metrics
roll_counter.add(1, {"roll.value": result})

# traces
with tracer.start_as_current_span("roll") as rollspan:
    rollspan.set_attribute("roll.value", result)
```

## Esecuzione

Il file carica `.env` con `load_dotenv()`, quindi basta eseguirlo (anche con il debugger). Dalla radice del repository:

```bash
uv run python main_05_manual_instrumentation_appInsights.py
```

```bash
curl "http://localhost:8080/rolldice"
```

## Cosa arriva in Application Insights

Dopo qualche minuto, in **Logs**:

| Tabella | Contenuto |
|---|---|
| `dependencies` | lo span `roll`, con `roll.value` |
| `customMetrics` | la metrica `dice.rolls`, inviata ogni 60 secondi |
| `exceptions` | la `ZeroDivisionError` delle richieste fallite |
| `traces` | le righe di log di Flask (`werkzeug`), che non compaiono più nel terminale |
| `performanceCounters` | CPU e memoria, raccolte in automatico |
| `requests` | **niente** (vedi sotto) |

## Limiti di questo esempio

- **Le richieste HTTP non vengono tracciate.** `from flask import Flask` precede `configure_azure_monitor()`, quindi Flask non viene strumentato. Per ottenerle, la configurazione deve avvenire prima dell'import (vedi [Modulo di configurazione separato](../principi/README.md#modulo-di-configurazione-separato)).
- **Le richieste fallite non producono né span né metrica**, perché l'errore avviene prima di entrambi.
- Di conseguenza, span ed eccezioni **non sono correlati** a una richiesta.
