# AI_NOTES

I built this with **Claude Code (Claude Opus)** as the pair, driving it from a written plan
rather than prompt-by-prompt. This file is the honest account of who wrote what.

---

## 1. What was AI-generated vs written by me

**AI-generated: effectively all of the code.** Every file in `src/` and `tests/`, plus
`conftest.py`, `requirements.txt` and the README, was produced by Claude. I did not
hand-type the implementation.

**Mine: the specification, the architecture decisions and the review.** Concretely, the
things in this repo that exist because I decided them, not because the model proposed them:

| Decision | Mine |
| --- | --- |
| Stack: Python + FastAPI, JSON file storage, Swagger as the single bonus | I picked these from options it laid out |
| Cutting `GET /expenses/{id}` and `GET /expenses/totals-by-category` | The model's first plan included both. I cut them: neither is in the assignment email, and the brief says an automated process reviews the repo, so I did not want endpoints outside the spec |
| Explicit `201` / `204` status codes | Its plan said "create → 200-shape". I told it REST conventions for this API are `201` on create and `204` on delete, and to test for them |
| Repo layout matching the email exactly | I told it to add no top-level folders beyond what the email lists |
| Commit history in five named steps instead of one dump | My instruction, so the history reads like work |
| The `mode` field | I built a browser client for this API separately (not part of this submission) and it records a payment method, which the assignment spec does not mention. I chose to add `mode` to the model with a `"cash"` default rather than drop the field, so a client that omits it still gets a `201` and older records still load |
| Sequencing | I stopped it from writing backend code until I had settled the client side, so the API surface was decided once rather than retrofitted |

Rough split: **~95% of the lines are AI-generated, ~100% of the decisions are mine.** The
model was fast at typing and good at catching its own edge cases; it was not the one
deciding what this project should be.

## 2. What I validated, tested, or changed — and why

I did not accept the output on trust. What I changed in the code that is in this repo, and
what was checked afterwards:

**Changed: the status codes.** Its plan returned `200` from every endpoint. I made `POST`
return **`201`** with the created object and `DELETE` return **`204`** with an empty body,
because those are the conventional answers for create and delete and a reviewer reading the
API should not have to wonder. Both are asserted in the tests, so they cannot silently
regress — see `test_add_expense_returns_201_and_assigns_an_id` and
`test_delete_returns_204_and_removes_the_expense` in `tests/test_api.py`.

**Changed: cut two endpoints out of the API surface before they were written.** Its plan added
`GET /expenses/{id}` and `GET /expenses/totals-by-category`. Neither is in the brief, and the
brief says an automated process does the review, so extra surface is risk with no upside.
`src/main.py` has exactly the five operations the assignment lists.

**Changed: what the repository contains.** It wanted to commit my browser client and its
design files alongside the API. I stripped them out — the brief names four things it wants
to see, and anything else is something a reviewer has to wade through first.

**Changed: how the store is tested.** Its first approach cached expenses in a module-level
list, which forced the tests to re-import the module to get a clean slate. I had it read the
file per request and take the path from `EXPENSES_FILE` instead, so `conftest.py` points each
test at its own temp file. That is why there is no `unittest.mock` anywhere in the suite —
the only test-only machinery is one `monkeypatch.setenv` for the data-file path.

**Validated: the test suite (22 tests, `pytest`).** I asked for tests that cover the failure modes, not
just the happy path: `422` on negative/zero/blank/missing/non-numeric input, `404` on
deleting an unknown id, case-insensitive category matching, `0` total on an empty store,
persistence after reload, and an API that still answers `200` when the JSON file has been
corrupted by hand.

**Validated: every endpoint driven with `curl` against a live server**, not just the test client —
including a real restart to prove `data/expenses.json` persistence, and confirming
`DELETE` returns `204` then `404` on a repeat.

**Validated: from a clean checkout, the way it will be graded.** I cloned the pushed repo into
an empty directory, made a fresh virtualenv, and ran the README's commands verbatim — then
ran `pytest`, `pytest tests/` and `pytest tests/test_api.py`, because I do not know which
form the automated review uses and all three needed to pass. They do. I also started the
server from that clean clone and confirmed `data/` is created on the first write rather
than assumed to exist.

**A real bug caught by reading a library instead of trusting the model.** Separately from
this repo I built a browser client against this API. The model's first version refetched
category totals from `componentDidUpdate(prevProps, prevState)`; reading the framework's
source showed it invokes that hook with **only** `prevProps`, so `prevState` would have been
`undefined` and every state update would have thrown. Moved to an explicit callback instead.
The code looked completely normal and would have broken on the first click — the lesson I
took from it is that plausible-looking AI output has to be checked against the library's
actual source, not against how the API is usually shaped.

**Two false alarms I ran down rather than "fixing".** A `POST` with an em dash in the title
returned `400` — the cause was my shell mangling the argument, not the API; re-sent as a
UTF-8 file it returned `201`, including a Devanagari category. And one of my own checks
failed because I compared a total against `24683.45` while the client correctly displayed
`₹24,683.45`. Both times the assertion was wrong, not the code. Worth recording, because
"the test failed so change the code" is exactly how a real bug gets introduced.

**Environment friction, for the record:** `pip install` failed on this machine with
`CERTIFICATE_VERIFY_FAILED` (corporate TLS interception). I installed locally with
`--trusted-host` and deliberately kept it out of `requirements.txt` and the README, because
it is a property of my laptop, not of this project.

## 3. AI suggestions I decided not to use

- **Extra endpoints** — `GET /expenses/{id}` and `GET /expenses/totals-by-category` were in
  the first plan. Cut: neither is in the brief, and a client can compute a category split
  from the list it already has, so the second one bought nothing.
- **A service layer and a repository interface** over five endpoints and a list. It offered
  the structure; I said no. One interface with one implementation is indirection with no
  payoff, and it makes the whole thing harder to read than the thing it wraps.
- **SQLite / SQLAlchemy.** The email says no database is required. A 40-line JSON store does
  the job and keeps install to one `pip install`.
- **In-memory-only storage.** Simpler still, but the reviewer restarts the server between
  the README steps and would watch their data vanish. The JSON file costs almost nothing.
- **A `Literal` enum for `mode`.** Tempting for stricter validation, but a client may add a
  payment method later and I would rather not have older records fail to load. It is a
  lowercased, length-capped string instead.
- **A module-level cache in the store.** Proposed to avoid re-reading the file per request.
  Dropped: it introduced a stale-data path and a test-isolation problem to save microseconds
  on a personal expense list (see section 2).
- **More than one bonus.** Docker, a monthly-summary endpoint and search were all on the
  table. The email says pick at most one; Swagger came free with FastAPI, so the rest would
  have been ignoring the instructions rather than doing extra credit.
- **Committing everything I had.** The browser client, its design files and my build plan all
  sit outside this repo. The brief asks for `README.md`, `AI_NOTES.md`, `src/` and `tests/`,
  and says an automated process reviews it — so the repo contains exactly what is needed to
  install, run and test the API, and nothing a reviewer has to wade through.
