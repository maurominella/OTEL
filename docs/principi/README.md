[← Indice](../../README.md)

# Principi generali

## I segnali

| Segnale | Risponde alla domanda |
|---|---|
| **Log** | Cosa è successo? (messaggi con data, livello e origine) |
| **Trace** | Che percorso ha fatto una richiesta e quanto è durata ogni operazione? |
| **Metriche** | Quanto, quante volte? (valori numerici aggregati nel tempo) |

Un trace è composto da **span**, uno per operazione. Gli span dello stesso trace hanno lo stesso `trace_id` e sono legati da una relazione padre-figlio.

## Chi invia e chi riceve

```text
┌──────────── processo dell'applicazione (sender) ────────────┐
│ codice → SDK (TracerProvider) → exporter                    │ ── rete ──►  receiver
└─────────────────────────────────────────────────────────────┘              (Application Insights,
                                                                              OpenTelemetry Collector...)
```

| Pezzo | Ruolo |
|---|---|
| **API** | Le chiamate usate nel codice, ad esempio `trace.get_tracer()` |
| **SDK** | La libreria che gestisce davvero i dati (ad esempio il `TracerProvider`) |
| **Exporter** | Spedisce i dati a una destinazione |
| **Receiver** | Riceve i dati; è un sistema separato, anche su un'altra macchina |

- L'SDK **non è un altro programma**: è una libreria che lavora dentro il processo dell'applicazione.
- Con l'exporter `console` **non c'è nessun receiver**: è l'applicazione stessa a scrivere sul terminale.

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

Usare **uno solo** dei due metodi, non entrambi insieme.

## Quando i dati si perdono

- **SDK non configurato:** i dati vengono scartati subito, senza errori.
- **Destinazione irraggiungibile:** l'exporter riprova; se non riesce, i dati possono andare persi.
