[← Indice](../../README.md)

# Predisposizione dell'ambiente

Non serve un `requirements.txt`. L'ambiente è descritto interamente da:

| File | A cosa serve |
|---|---|
| `.python-version` | Versione di Python da usare (3.13) |
| `pyproject.toml` | Dipendenze dirette |
| `uv.lock` | Versioni esatte di tutti i pacchetti |

## Passi

1. Installare [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Dalla radice del repository, creare l'ambiente:

   ```bash
   uv sync --locked
   ```

   Viene creata la cartella `.venv` con i pacchetti del lock file, scaricando Python 3.13 se necessario.

3. Attivare l'ambiente (oppure anteporre `uv run` ai comandi):

   ```bash
   source .venv/bin/activate      # Linux / macOS
   .venv\Scripts\activate         # Windows
   ```

4. Solo per Application Insights: creare nella radice del repository un file `.env` (ignorato da git):

   ```text
   APPLICATIONINSIGHTS_CONNECTION_STRING="<connection-string>"
   ```

   `monitoring_appinsights.py` lo carica da solo. Per gli script che non lo importano, usare `uv run --env-file .env ...`.

## Gestione delle dipendenze

Per aggiungere un pacchetto: `uv add <package>`.

Se uno strumento richiede un `requirements.txt`, va generato anziché mantenuto a mano:

```bash
uv export --no-hashes -o requirements.txt
```
