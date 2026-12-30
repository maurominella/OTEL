[← Indice](../../README.md)

# Principi generali

## I segnali

| Segnale | Risponde alla domanda |
|---|---|
| **Log** | Cosa è successo? (messaggi con data, livello e origine) |
| **Trace** | Che percorso ha fatto una richiesta e quanto è durata ogni operazione? Un trace è composto da **span**, uno per operazione, che hanno lo stesso `trace_id` e sono legati da una relazione padre-figlio. |
| **Metriche** | Quanto, quante volte? (valori numerici aggregati nel tempo) |

## Chi invia e chi riceve

1. All'avvio dell'applicazione, **qualcuno deve caricare e configurare l'SDK** di OpenTelemetry, che crea un **punto di raccolta locale**, interno al processo dell'applicazione (ad esempio il `TracerProvider`). Non succede da sé: lo fa `opentelemetry-instrument` dall'esterno, oppure il codice (ad esempio con `configure_azure_monitor()`).
2. Il codice dell'applicazione, se strumentato, e le librerie già strumentate **inviano le informazioni** a questo punto di raccolta.
3. Il punto di raccolta le passa all'**exporter**, che ha il compito di inviarle all'esterno.
4. All'esterno le riceve il **receiver**, che a sua volta può salvarle in un database per analisi e rappresentazioni. Con Application Insights il database è il workspace di Log Analytics, che si interroga con KQL.

```text
┌──────────── processo dell'applicazione (sender) ────────────┐
│ applicazione e librerie                                     │
│        ↓                                                    │
│ SDK: punto di raccolta locale  →  exporter                  │ ── rete ──►  receiver  ──►  database  ──►  analisi e grafici
└─────────────────────────────────────────────────────────────┘
```

| Pezzo | Ruolo |
|---|---|
| **API** | Le chiamate usate nel codice. `trace.get_tracer()` restituisce un **tracer**, cioè il riferimento con cui il codice invia span al punto di raccolta locale. Non crea il punto di raccolta: quello lo crea l'SDK |
| **SDK** | La libreria che raccoglie e gestisce i dati (ad esempio il `TracerProvider`) |
| **Exporter** | Riceve i dati dal punto di raccolta locale e li spedisce a una destinazione. Sta **dentro il processo dell'applicazione**, collegato all'SDK |
| **Receiver** | Riceve i dati; è un sistema separato, esterno al processo, anche su un'altra macchina (Application Insights, OpenTelemetry Collector...) |

- L'SDK **non è un altro programma**: è una libreria che lavora dentro il processo dell'applicazione.
- `get_tracer()` si può chiamare anche prima che l'SDK sia configurato: il tracer si collega al punto di raccolta quando questo viene creato. Se non viene mai creato, gli span vengono scartati.
- L'exporter non è necessariamente compreso nel pacchetto dell'SDK: `ConsoleSpanExporter` è in `opentelemetry-sdk`, mentre `AzureMonitorTraceExporter` è nel pacchetto separato `azure-monitor-opentelemetry-exporter`. Tra l'SDK e l'exporter lavora un **processor**, che decide quando consegnare gli span.
- Il punto di raccolta locale **non è l'OpenTelemetry Collector**. Il Collector è un programma separato che, per l'applicazione, sta **allo stesso livello logico di Application Insights**: è un receiver esterno. La differenza è che di norma il Collector non conserva né analizza i dati: li riceve, li elabora e li inoltra a una o più destinazioni, tra cui Application Insights.
- Con l'exporter `console` **non c'è nessun receiver**: è l'applicazione stessa a scrivere sul terminale.

### Serve citare OpenTelemetry nel codice?

**No**, se l'SDK viene caricato dall'esterno: [main_01](../main_01/README.md#telemetria-senza-modificare-il-codice) non contiene una riga di OpenTelemetry. I pacchetti devono però essere **installati nell'ambiente**.

**Flask non include OpenTelemetry** e non lo carica da sé:

| Cosa serve per lo span di una richiesta | Chi lo fornisce |
|---|---|
| l'applicazione web | `flask` |
| la strumentazione di Flask | il pacchetto separato `opentelemetry-instrumentation-flask` |
| il caricamento dell'SDK e l'attivazione della strumentazione | `opentelemetry-instrument` o il codice |

Con il solo `python main_01_no-instrumentation.py` nessun modulo di OpenTelemetry viene caricato. Altre librerie, invece, chiamano da sé l'API di OpenTelemetry, ma anche in quel caso serve che qualcuno configuri l'SDK (vedi [Librerie già strumentate](#librerie-già-strumentate)).

## Parti generiche e parti specifiche di una piattaforma

Quando si inviano dati ad Application Insights si usano **entrambe**: tutto ciò che crea e gestisce i dati è OpenTelemetry generico; di specifico c'è solo ciò che li **spedisce**, cioè l'exporter.

```text
codice → API → SDK → exporter Azure Monitor → Application Insights
        └─── generico ───┘ └──── specifico ────┘
```

| Pacchetto | Cosa fa | Specifico di Azure? |
|---|---|---|
| `opentelemetry-api` | le chiamate nel codice, ad esempio `trace.get_tracer()` | no |
| `opentelemetry-sdk` | `TracerProvider` e invio a gruppi degli span | no |
| `opentelemetry-instrumentation-flask` | span automatico delle richieste HTTP | no |
| `azure-monitor-opentelemetry-exporter` | traduce i dati nel formato di Application Insights e li invia | **sì** |
| `azure-monitor-opentelemetry` | la **distro**: mette insieme i pacchetti precedenti e offre `configure_azure_monitor()` | **sì** |

Nel progetto basta dichiarare `azure-monitor-opentelemetry`: gli altri arrivano come sue dipendenze.

| Esempio | Dove compare la parte specifica |
|---|---|
| [main_03](../main_03/README.md) | solo nel comando di avvio (`--traces_exporter azure_monitor_...`); il codice è generico |
| [main_05](../main_05/README.md) | `configure_azure_monitor()` |
| [main_06](../main_06/README.md) | gli exporter `AzureMonitor...Exporter`; il resto è SDK generico |
| [main_07](../main_07/README.md) | in `monitoring_appinsights.py`; l'applicazione usa solo l'API generica |

Per cambiare piattaforma si **sostituisce l'exporter** (o il modulo di configurazione): `get_tracer()` e gli span restano invariati.

## Il legame tra codice e configurazione

`trace.get_tracer()` usa il `TracerProvider` globale del processo. Il nome passato (ad esempio `"diceroller.tracer"`) è solo un'etichetta che indica chi ha creato lo span.

È lo stesso meccanismo del modulo `logging`:

| `logging` | OpenTelemetry |
|---|---|
| `logging.getLogger()` | `trace.get_tracer()` |
| `logging.basicConfig()` | `TracerProvider` + exporter |
| senza configurazione, `info` non si vede | senza configurazione, gli span non si vedono |

Verifica:

```bash
python -c "from opentelemetry import trace; print(type(trace.get_tracer_provider()).__name__)"
# ProxyTracerProvider  -> placeholder, spans are discarded

opentelemetry-instrument --traces_exporter console --metrics_exporter none --logs_exporter none \
  python -c "from opentelemetry import trace; print(type(trace.get_tracer_provider()).__name__)"
# TracerProvider       -> the real one
```

## Strumentazione automatica e manuale

| Compito | Chi lo fa | Serve scrivere codice? |
|---|---|---|
| Raccogliere informazioni standard (ad esempio le richieste HTTP) | strumentazione automatica | no |
| Raccogliere informazioni proprie dell'applicazione (ad esempio `roll.value`) | il codice, con `tracer` | sì |
| Spedire i dati | SDK + exporter | no con `opentelemetry-instrument`, altrimenti sì |

## Librerie già strumentate

Molte informazioni esistono già senza scrivere codice: manca solo un punto di raccolta.

| Caso | Esempio | Cosa serve |
|---|---|---|
| La libreria usa il modulo standard `logging` | `werkzeug` | un handler che raccolga i messaggi |
| La libreria chiama direttamente l'API OpenTelemetry | alcuni SDK e framework | un provider configurato |
| La libreria non fa nulla di tutto ciò, ma esiste un pacchetto di strumentazione | Flask con `opentelemetry-instrumentation-flask` | attivare il pacchetto e configurare un provider |

`opentelemetry-instrument` si occupa di tutto questo dall'esterno: vedi l'esempio in [main_01](../main_01/README.md#telemetria-senza-modificare-il-codice). Ciò che viene scritto con `print` non viene mai raccolto.

## Configurare l'SDK: fuori o dentro il codice

| | Dall'esterno | Nel codice |
|---|---|---|
| Come | `opentelemetry-instrument ...` | creando `TracerProvider` ed exporter |
| Avvio | tramite il comando | `python file.py` o debugger |
| Cambiare destinazione | opzioni del comando | modifica del codice o della sua configurazione |
| Strumentazione automatica | inclusa | da attivare esplicitamente |

`opentelemetry-instrument` non è un server in ascolto: è un programma di avvio che configura l'SDK e poi esegue l'applicazione nello stesso processo.

Usare **uno solo** dei due metodi. Combinandoli vince la configurazione esterna, che parte per prima: la destinazione dei trace indicata nel codice viene ignorata, anche senza avvisi visibili.

## Dove specificare la destinazione

| Situazione | Scelta | Come |
|---|---|---|
| La piattaforma è nota e stabile (ad esempio Application Insights) | nel codice | si configura l'SDK per quella piattaforma |
| Il codice deve restare indipendente dalla piattaforma | all'avvio | opzioni di `opentelemetry-instrument` |

In entrambi i casi indirizzi e chiavi restano fuori dal codice, ad esempio in `.env`.

## Modulo di configurazione separato

Una via di mezzo è isolare la configurazione in un modulo, uno per piattaforma, come [monitoring_appinsights.py](../../monitoring_appinsights.py). L'applicazione si limita a importarlo (esempio completo in [main_07](../main_07/README.md)):

```python
from monitoring_appinsights import logger  # must come before "from flask import Flask"

from flask import Flask
```

- Il modulo si attiva solo se è definita `APPLICATIONINSIGHTS_CONNECTION_STRING`; altrimenti il `logger` scrive solo sulla console.
- Con quel solo `import` si ottengono il `logger` e anche i trace delle richieste.

L'**ordine degli import** è importante:

| Posizione di `from monitoring_appinsights import logger` | Flask strumentato |
|---|---|
| prima di `from flask import Flask` | sì |
| dopo | **no**: i trace delle richieste mancano, senza alcun errore |

### È un middleware?

Il modulo di per sé no: è **configurazione**, eseguita una sola volta all'avvio. Attiva però la strumentazione di Flask, che avvolge l'applicazione e intercetta ogni richiesta: **quella parte** si comporta da middleware.

## Nomi in Application Insights

> **Attenzione:** la tabella `traces` **non contiene i trace** di OpenTelemetry, ma i **log**. Il nome viene dalla terminologia di Application Insights precedente a OpenTelemetry.

| In OpenTelemetry | Tabella in Application Insights | Tabella nel Log Analytics workspace |
|---|---|---|
| Span di una richiesta ricevuta (`SpanKind.SERVER`) | `requests` | `AppRequests` |
| Span interno o di una chiamata in uscita | `dependencies` | `AppDependencies` |
| Log | **`traces`** | `AppTraces` |
| Metriche | `customMetrics` | `AppMetrics` |
| Eccezioni | `exceptions` | `AppExceptions` |

La seconda colonna vale aprendo **Logs** dalla risorsa Application Insights, la terza aprendolo dal workspace.

I campi che ricostruiscono un trace:

| OpenTelemetry | Application Insights |
|---|---|
| `trace_id` | `operation_Id` |
| `span_id` | `id` |
| `parent_id` | `operation_ParentId` |
| `attributes` | `customDimensions` |

Per vedere un trace come albero: **Investigate → Search**, poi un clic sulla richiesta. Per interrogarlo con KQL vedi l'esempio in [main_03](../main_03/README.md#query-kql-sui-trace).

## Quando i dati si perdono

- **SDK non configurato:** i dati vengono scartati subito, senza errori.
- **Destinazione irraggiungibile:** l'exporter riprova; se non riesce, i dati possono andare persi.
