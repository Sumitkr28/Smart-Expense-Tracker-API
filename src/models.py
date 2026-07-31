"""Request/response schemas. Pydantic does all the validation — no hand-rolled checks."""

from datetime import date as Date

from pydantic import BaseModel, Field, field_validator


class ExpenseIn(BaseModel):
    """What a client sends. `id` is server-assigned, so it isn't here."""

    title: str = Field(min_length=1, max_length=200, examples=["Coffee"])
    amount: float = Field(gt=0, examples=[4.5])
    category: str = Field(min_length=1, max_length=50, examples=["food"])
    date: Date = Field(examples=["2026-07-31"])
    # not in the original spec — the UI has a "Paid by" control. Defaulted so a client
    # that omits it still works, and so records written before it existed still load.
    mode: str = Field(default="cash", min_length=1, max_length=20, examples=["upi"])

    @field_validator("title", "category", "mode")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        # min_length runs before this, so "   " would otherwise slip through
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value

    @field_validator("category", "mode")
    @classmethod
    def _fold_case(cls, value: str) -> str:
        # stored lowercased so filtering "Food" and "food" hit the same bucket
        return value.lower()


class Expense(ExpenseIn):
    id: str = Field(examples=["3f8a1c"])
