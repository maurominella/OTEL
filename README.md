# OTEL

Esempi di logging e telemetria con OpenTelemetry, con particolare attenzione a Microsoft Foundry. L'obiettivo è riutilizzarli per aggiungere rapidamente il logging a una nuova applicazione.

## Per iniziare

| Documento | Contenuto |
|---|---|
| [Predisposizione dell'ambiente](docs/ambiente/README.md) | Installazione delle dipendenze con `uv` e file `.env` |
| [Principi generali](docs/principi/README.md) | Log, trace, SDK, exporter, strumentazione automatica e manuale |

## Esempi

Gli esempi sono numerati per complessità crescente e vengono documentati man mano che li analizziamo.

| File | Cosa fa | Documentazione |
|---|---|---|
| `main_01_no-instrumentation.py` | App Flask di partenza, solo `print`; telemetria ottenibile dall'esterno | [main_01](docs/main_01/README.md) |
| `main_02_standard-logging.py` | Modulo standard `logging`, su console o file | [main_02](docs/main_02/README.md) |
| `main_03_manual-instrumentation_traces.py` | Primo trace: span creato a mano | [main_03](docs/main_03/README.md) |
| `main_04_manual-instrumentation_metrics.py` | Prima metrica: contatore dei lanci, SDK configurato nel codice | [main_04](docs/main_04/README.md) |
| `main_05_manual_instrumentation_appInsights.py` | Trace e metriche su Application Insights con la distro Azure Monitor | [main_05](docs/main_05/README.md) |
| `main_06_manual_instrumentation_appInsights low level.py` | Come sopra, configurando gli exporter a mano | [main_06](docs/main_06/README.md) |
| `main_07_logs_traces_appInsights.py` | Caso minimo riutilizzabile: log e trace con `monitoring_appinsights.py` | [main_07](docs/main_07/README.md) |
| `monitoring_appinsights.py` | Modulo di configurazione per Application Insights (analisi di dettaglio da fare) | [principi](docs/principi/README.md#modulo-di-configurazione-separato) |

## Microsoft Foundry

| Documento | Lingua |
|---|---|
| [foundry_observability_IT.md](foundry_observability_IT.md) | Italiano |
| [foundry_observability.md](foundry_observability.md) | Inglese |
