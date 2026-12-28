[← Indice](../../README.md)

# main_01: nessuna strumentazione

File: [main_01_no-instrumentation.py](../../main_01_no-instrumentation.py)

È il punto di partenza degli esempi successivi: un'app web con la route `/rolldice` (parametro facoltativo `player`) che restituisce un numero casuale da 1 a 6. Usa solo `print`.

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

## Debug in VS Code

Selezionare l'interprete di `.venv`, mettere un breakpoint in `roll_dice` ed eseguire **Python Debugger: Debug Python File**. Il breakpoint scatta quando arriva una richiesta.
