# Python Compiler (Flask + SQLAlchemy)

A simple, readable Flask app to run small Python snippets in the browser.
It stores each run (code, output, error, timestamp) using SQLAlchemy (SQLite by default).

> Note: The in-app sandbox is minimal and intended for learning. Do not expose it to the public without a proper sandbox.

## Features
- Editor page to run Python code (no page reload)
- JSON API: `POST /api/run` → `{ output, error, runtime_ms }`
- History page with last runs + Clear history
- Safe imports allowlist (e.g., `math`, `random`, `datetime`, `json`, etc.)
- Output capped and runtime measured

## Requirements
- Python 3.10+

## Setup
```bash
pip install -r requirements.txt
python app.py
```
Then open http://127.0.0.1:5000

## Configuration
- Default DB: SQLite file `app.db` in project root.
- To override DB: set `APP_DATABASE_URL` env var.
- Execution timeout: `EXECUTION_TIMEOUT_SECONDS` (default 3).

Example `.env` (optional):
```env
APP_DATABASE_URL=sqlite:///app.db
SECRET_KEY=dev-secret-key
EXECUTION_TIMEOUT_SECONDS=3
```

## API
- `POST /api/run`
  - Body: `{"code": "print('hi')"}`
  - Response: `{"output": "hi\n", "error": null, "runtime_ms": 1}`

## Allowed imports (subset)
`math`, `cmath`, `random`, `statistics`, `itertools`, `functools`, `collections`, `decimal`, `fractions`, `datetime`, `re`, `string`, `heapq`, `bisect`, `array`, `typing`, `json`, `uuid`, `time`

If you need more, extend `ALLOWED_MODULES` in `app/routes.py`.

## Project Structure
```
app/
  __init__.py      # Flask app factory + db init
  models.py        # SQLAlchemy models
  routes.py        # Views, API, code execution
  templates/
    base.html
    index.html
    history.html
config.py          # Config (SQLite by default)
app.py             # Entrypoint
requirements.txt
```

## Notes on security
- The executor restricts builtins and imports, adds a short timeout, and limits output.
- This is not a secure sandbox. Do not run with untrusted users.

## Deploy (quick options)
- Development: `python app.py` (debug server)
- Production: use a WSGI server (e.g., gunicorn or waitress) behind a reverse proxy.

