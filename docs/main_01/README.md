[← Indice](../../README.md)

# main_01: nessuna strumentazione

File: [main_01_no-instrumentation.py](../../main_01_no-instrumentation.py)

È il punto di partenza degli esempi successivi: un'app web con la route `/rolldice` (parametro facoltativo `player`) che restituisce un numero casuale da 1 a 6. Usa solo `print`.

## Il codice

La route, con l'unica "traccia" di ciò che succede affidata a `print`:

```python
@app.route("/rolldice")
def roll_dice():
    player = request.args.get('player', default=None, type=str)
    result = str(roll())
    if player:
        print("%s is rolling the dice: %s", player, result)
    else:
        print("Anonymous player is rolling the dice: %s", result)
    return result
```

L'avvio del server, che permette di eseguire e fare il debug del file direttamente:

```python
if __name__ == "__main__":
    app.run(port=8080)
```

## Esecuzione

Dalla radice del repository:

```bash
uv run python main_01_no-instrumentation.py
```

Da un altro terminale:

```bash
curl "http://localhost:8080/rolldice?player=Mauro"
```

## Risultato

`curl` riceve il valore del dado (ad esempio `5`) e il terminale del server mostra:

```text
%s is rolling the dice: %s Mauro 5
```

I segnaposto `%s` vengono stampati così come sono perché `print` non li sostituisce (`logger` sì). Non ci sono livelli, data e ora, né destinazioni configurabili.

## Telemetria senza modificare il codice

Il file non contiene una riga di OpenTelemetry, ma usa librerie che producono già informazioni, direttamente o tramite un pacchetto di strumentazione. Basta offrire loro, dall'esterno, un punto di raccolta:

```bash
uv run opentelemetry-instrument --traces_exporter console --logs_exporter console --metrics_exporter none \
  python main_01_no-instrumentation.py
```

Chiamando di nuovo `curl`, dopo qualche secondo il terminale del server mostra anche il **trace** della richiesta GET (estratto):

```json
{
    "name": "GET /rolldice",
    "kind": "SpanKind.SERVER",
    "attributes": {
        "http.method": "GET",
        "http.route": "/rolldice",
        "http.status_code": 200
    }
}
```

e il **log** della stessa richiesta (estratto):

```json
{
    "body": "127.0.0.1 - - [28/Dec/2026 18:28:06] \"GET /rolldice?player=Mauro HTTP/1.1\" 200 -",
    "severity_text": "INFO"
}
```

| Cosa | Da dove arriva | Come viene raccolto |
|---|---|---|
| Span `GET /rolldice` | Flask, tramite il pacchetto `opentelemetry-instrumentation-flask` | `TracerProvider` configurato dall'esterno |
| Log della richiesta | `werkzeug` (il server di Flask), che usa già il modulo `logging` | handler di OpenTelemetry aggiunto al logger root |
| Messaggio di `print` | il nostro codice | **non viene raccolto**: resta semplice testo |

- Con `--logs_exporter none` le righe di log di `werkzeug` non compaiono più: vengono raccolte e scartate.
- Nel log il `trace_id` è a zero, perché `werkzeug` scrive la riga al di fuori dello span.

Come funziona: [Librerie già strumentate](../principi/README.md#librerie-già-strumentate).

## Debug in VS Code

Selezionare l'interprete di `.venv`, mettere un breakpoint in `roll_dice` ed eseguire **Python Debugger: Debug Python File**. Il breakpoint scatta quando arriva una richiesta.
