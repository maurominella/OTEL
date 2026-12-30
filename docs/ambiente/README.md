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

4. Solo per Application Insights: creare nella radice del repository il file `.env`, partendo da [.env.sample](../../.env.sample):

   ```bash
   cp .env.sample .env
   ```

   Poi sostituire il segnaposto in `.env` con la connection string vera:

   ```text
   APPLICATIONINSIGHTS_CONNECTION_STRING="<connection-string>"
   ```

   | File | Contenuto | In git |
   |---|---|---|
   | `.env.sample` | solo i nomi delle variabili, con segnaposto | sì |
   | `.env` | i valori veri, chiavi comprese | **no** (escluso da `.gitignore`) |

   Non scrivere mai valori veri in `.env.sample`. Quando si aggiunge una variabile a `.env`, aggiungerne il nome anche in `.env.sample`.

   Come viene caricato `.env` dipende da dove è configurato l'SDK:

   | Configurazione | Come si carica `.env` |
   |---|---|
   | nel codice (`main_05`, `main_06`, `monitoring_appinsights.py`) | `load_dotenv()` nel codice |
   | esterna, con `opentelemetry-instrument` | `uv run --env-file .env ...` |

## Gestione delle dipendenze

Per aggiungere un pacchetto: `uv add <package>`.

Se uno strumento richiede un `requirements.txt`, va generato anziché mantenuto a mano:

```bash
uv export --no-hashes -o requirements.txt
```
