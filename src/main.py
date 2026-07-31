"""Smart Expense Tracker API — add, list, filter, total and delete personal expenses."""

from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import store
from .models import Expense, ExpenseIn

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(
    title="Smart Expense Tracker API",
    description="Personal expense tracking. Expenses live in a JSON file — no database.",
    version="1.0.0",
)

# Open CORS so a browser client on another origin (or opened from disk over file://) can
# call the API. Everything here is public read/write anyway — there is nothing to protect.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

CategoryQuery = Query(default=None, description="Filter by category (case-insensitive)")


def _filtered(category: str | None) -> list[dict]:
    expenses = store.load()
    if not category:
        return expenses
    wanted = category.strip().lower()
    return [e for e in expenses if e["category"] == wanted]


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse("/app/" if FRONTEND_DIR.is_dir() else "/docs")


@app.post("/expenses", response_model=Expense, status_code=201, summary="Add an expense")
def add_expense(payload: ExpenseIn) -> Expense:
    expense = Expense(id=uuid4().hex[:8], **payload.model_dump())
    expenses = store.load()
    expenses.append(expense.model_dump(mode="json"))
    store.save(expenses)
    return expense


@app.get("/expenses", response_model=list[Expense], summary="View all expenses")
def list_expenses(category: str | None = CategoryQuery) -> list[dict]:
    return _filtered(category)


# declared before /expenses/{id} so "total" is never matched as an id
@app.get("/expenses/total", summary="Total expenses, overall or for one category")
def total_expenses(category: str | None = CategoryQuery) -> dict:
    expenses = _filtered(category)
    # ponytail: floats for money — rounding at the edge is enough for a read-only total.
    # Switch to Decimal (or integer cents) if amounts ever get arithmetic done on them.
    return {
        "total": round(sum(e["amount"] for e in expenses), 2),
        "category": category.strip().lower() if category else None,
        "count": len(expenses),
    }


@app.delete("/expenses/{expense_id}", status_code=204, summary="Delete an expense")
def delete_expense(expense_id: str) -> Response:
    expenses = store.load()
    remaining = [e for e in expenses if e["id"] != expense_id]
    if len(remaining) == len(expenses):
        raise HTTPException(status_code=404, detail=f"No expense with id {expense_id!r}")
    store.save(remaining)
    return Response(status_code=204)


# Optional: if a frontend/ directory exists next to src/, serve it at /app. Mounted last so
# it can never shadow an API route, and skipped entirely when the directory isn't there.
if FRONTEND_DIR.is_dir():
    app.mount("/app", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
