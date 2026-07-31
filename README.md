# Smart Expense Tracker API

A REST API for tracking personal expenses, built with **FastAPI**.

## What it does

- **Add an expense** — title, amount, category and date; the server assigns the `id`
- **View all expenses** — the full list, newest data straight off disk
- **Filter by category** — case-insensitive, so `Food` and `food` are one bucket
- **Total spend** — overall, or scoped to a single category
- **Delete an expense** — by id, with a clear `404` when it does not exist
- **Validation on every write** — amount must be greater than `0`, title and category
  cannot be blank, dates must be `YYYY-MM-DD`; anything else comes back as a `422` naming
  the field that failed
- **Persistent storage without a database** — expenses live in a local JSON file, so they
  survive a restart and you can read or edit them by hand
- **Interactive API docs** — full OpenAPI / Swagger UI at <http://localhost:8000/docs>,
  where every endpoint can be tried from the browser

---

## Requirements

Python 3.11 or newer. Nothing else — no database, no Docker, no external services.

## Install

```bash
python -m venv .venv
```

Activate it:

```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Windows (cmd)
.venv\Scripts\activate.bat

# macOS / Linux
source .venv/bin/activate
```

Then install the dependencies:

```bash
pip install -r requirements.txt
```

## Run the server

```bash
uvicorn src.main:app --reload
```

The API is now on <http://localhost:8000>.

- <http://localhost:8000/docs> — Swagger UI (try every endpoint from the browser)
- <http://localhost:8000/openapi.json> — the OpenAPI schema

## Run the tests

With the virtual environment activated and dependencies installed:

```bash
pytest
```

22 tests, roughly a second, no server needs to be running — each test drives the app
in-process against a temporary data file.

```text
......................                                                   [100%]
22 passed in 0.92s
```

---

## API

Base URL: `http://localhost:8000`

| Method   | Path                              | Description                          | Success |
| -------- | --------------------------------- | ------------------------------------ | ------- |
| `POST`   | `/expenses`                       | Add an expense                       | `201`   |
| `GET`    | `/expenses`                       | View all expenses                    | `200`   |
| `GET`    | `/expenses?category=food`         | Filter expenses by category          | `200`   |
| `GET`    | `/expenses/total`                 | Total of all expenses                | `200`   |
| `GET`    | `/expenses/total?category=food`   | Total for one category               | `200`   |
| `DELETE` | `/expenses/{id}`                  | Delete an expense                    | `204`   |

### The expense object

```json
{
  "title": "Coffee",
  "amount": 4.5,
  "category": "food",
  "date": "2026-07-31",
  "mode": "cash",
  "id": "d831232f"
}
```

| Field      | Rules                                                                    |
| ---------- | ------------------------------------------------------------------------ |
| `id`       | Assigned by the server — never sent by the client                        |
| `title`    | Required, non-blank                                                      |
| `amount`   | Required number, must be greater than `0`                                |
| `category` | Required, non-blank, stored lowercased so `Food` and `food` are the same |
| `date`     | Required, `YYYY-MM-DD`                                                   |
| `mode`     | Optional payment method (`cash`, `upi`, `card`, …), defaults to `"cash"` |

Invalid input returns `422` with a per-field message from pydantic. Deleting an id that
does not exist returns `404`.

### Examples

Add an expense:

```bash
curl -X POST http://localhost:8000/expenses \
  -H "Content-Type: application/json" \
  -d '{"title":"Coffee","amount":4.5,"category":"Food","date":"2026-07-31"}'
```

```json
{"title":"Coffee","amount":4.5,"category":"food","date":"2026-07-31","mode":"cash","id":"d831232f"}
```

View all expenses, then just one category:

```bash
curl http://localhost:8000/expenses
curl "http://localhost:8000/expenses?category=food"
```

Totals — overall, then for one category:

```bash
curl http://localhost:8000/expenses/total
# {"total":87.95,"category":null,"count":2}

curl "http://localhost:8000/expenses/total?category=food"
# {"total":4.5,"category":"food","count":1}
```

Delete an expense (`204`, empty body). Repeating it returns `404`:

```bash
curl -i -X DELETE http://localhost:8000/expenses/d831232f
```

Rejected input:

```bash
curl -X POST http://localhost:8000/expenses \
  -H "Content-Type: application/json" \
  -d '{"title":"Bad","amount":-5,"category":"x","date":"2026-07-31"}'
```

```json
{"detail":[{"type":"greater_than","loc":["body","amount"],"msg":"Input should be greater than 0","input":-5,"ctx":{"gt":0.0}}]}
```

### On Windows PowerShell

PowerShell's `curl` is an alias for `Invoke-WebRequest`, which takes different arguments.
Either use `curl.exe` explicitly with the commands above, or:

```powershell
Invoke-RestMethod -Method Post http://localhost:8000/expenses `
  -ContentType 'application/json' `
  -Body '{"title":"Coffee","amount":4.5,"category":"food","date":"2026-07-31"}'
```

---

## Project layout

```text
README.md              this file
AI_NOTES.md            how AI tools were used to build this
requirements.txt       dependencies
conftest.py            pytest fixtures (temp data file per test)
src/
  main.py              FastAPI app — all routes
  models.py            pydantic schemas + validation
  store.py             JSON file persistence
tests/
  test_api.py          22 tests over the real app
```

## Storage

Expenses are appended to `data/expenses.json`, which is created on the first write. The
file is read per request, so data survives a server restart and you can inspect or edit it
by hand. To point the API at a different file — which is how the tests isolate themselves —
set `EXPENSES_FILE`:

```bash
EXPENSES_FILE=/tmp/demo.json uvicorn src.main:app
```

## Notes on the design

- **Validation lives in pydantic**, not in hand-written `if` statements, so every rejection
  comes back as a consistent `422` naming the offending field.
- **The store has no cache and no lock.** It reads and rewrites the whole file per request.
  For a personal expense list that is the simplest thing that cannot go stale; concurrent
  writers would want SQLite instead.
- **`GET /expenses/total` also returns `category` and `count`** alongside `total`, so a
  client can label and cross-check a total without a second request.
- **Amounts are plain floats**, rounded to two decimals when totalled. Real money handling
  would use `Decimal` or integer cents.
