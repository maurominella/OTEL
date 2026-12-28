[← Indice](../../README.md)

# main_04: metriche con strumentazione manuale

File: [main_04_manual-instrumentation_metrics.py](../../main_04_manual-instrumentation_metrics.py)

La stessa app del dado, che introduce le **metriche**: conta i lanci, distinti per valore uscito. A differenza di [main_03](../main_03/README.md), l'SDK è configurato **nel codice**.

## Il codice

La configurazione dell'SDK, che esporta sulla console ogni 5 secondi:

```python
reader = PeriodicExportingMetricReader(
    ConsoleMetricExporter(),
    export_interval_millis=5000,  # 5 seconds
)
provider = MeterProvider(metric_readers=[reader])
metrics.set_meter_provider(provider)
```

La creazione del contatore:

```python
meter = metrics.get_meter("diceroller.meter")
roll_counter = meter.create_counter(
    "dice.rolls",
    description="The number of dice rolls by value",
)
```

L'aggiornamento a ogni lancio, con un attributo che distingue il valore uscito:

```python
roll_counter.add(i, {"roll.value": result})
```

| Pezzo | Ruolo | Corrispettivo nei trace |
|---|---|---|
| `MeterProvider` | gestisce le metriche | `TracerProvider` |
| `meter` | crea gli strumenti di misura | `tracer` |
| `roll_counter` | contatore che può solo aumentare | span |
| `PeriodicExportingMetricReader` | a intervalli regolari legge i valori e li passa all'exporter | span processor |
| `ConsoleMetricExporter` | scrive sulla console | `ConsoleSpanExporter` |

## Esecuzione

Il file non contiene `app.run()`, quindi va avviato con Flask, dalla radice del repository:

```bash
uv run flask --app main_04_manual-instrumentation_metrics run --port 8080
```

Da un altro terminale, chiamare più volte:

```bash
curl "http://localhost:8080/rolldice"
```

Non va avviato con `opentelemetry-instrument`: la configurazione esterna prevale e l'exporter definito nel codice non riceve nulla (vedi [Principi generali](../principi/README.md#configurare-lsdk-fuori-o-dentro-il-codice)).

## Risultato

Dopo tre lanci con risultati `4`, `4`, `3` (estratto):

```json
{
    "name": "dice.rolls",
    "data_points": [
        { "attributes": { "roll.value": 4 }, "value": 3 },
        { "attributes": { "roll.value": 3 }, "value": 3 }
    ]
}
```

- Le metriche non riportano i singoli eventi, ma **valori aggregati**: un totale per ogni combinazione di attributi.
- I totali sono **cumulativi** dall'avvio e vengono ristampati ogni 5 secondi, anche senza nuove richieste.
- Nel terminale non compaiono le righe delle richieste di Flask, perché il codice porta il logger `werkzeug` a `WARNING`.

## Errore noto nel contatore

I totali qui sopra sono sbagliati: ci si aspetterebbe `2` per il valore `4` e `1` per il valore `3`. Il codice somma il numero progressivo del lancio (`i`) invece di `1`:

| Lancio | Valore uscito | Aggiunto (`i`) |
|---|---|---|
| 1° | 4 | 1 |
| 2° | 4 | 2 |
| 3° | 3 | 3 |

La correzione è:

```python
roll_counter.add(1, {"roll.value": result})
```

La variabile globale `i` diventa così inutile.
