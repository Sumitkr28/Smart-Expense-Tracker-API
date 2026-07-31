"""End-to-end tests over the real app. No mocks — the store just writes to a temp file
(see the `temp_store` fixture in conftest.py)."""

from src import store

COFFEE = {"title": "Coffee", "amount": 4.5, "category": "food", "date": "2026-07-31"}
TRAIN = {"title": "Train ticket", "amount": 83.45, "category": "travel", "date": "2026-07-30"}


def add(client, **overrides):
    """POST one expense and return the created object."""
    response = client.post("/expenses", json={**COFFEE, **overrides})
    assert response.status_code == 201, response.text
    return response.json()


# --- add ---------------------------------------------------------------------


def test_add_expense_returns_201_and_assigns_an_id(client):
    response = client.post("/expenses", json=COFFEE)

    assert response.status_code == 201
    created = response.json()
    assert created["id"]
    assert created["title"] == "Coffee"
    assert created["amount"] == 4.5
    assert created["category"] == "food"
    assert created["date"] == "2026-07-31"
    assert created["mode"] == "cash"  # default, the UI's "Paid by" field is optional


def test_ids_are_unique(client):
    assert add(client)["id"] != add(client)["id"]


def test_category_is_stored_lowercased(client):
    assert add(client, category="Food")["category"] == "food"


# --- view / filter -----------------------------------------------------------


def test_list_returns_everything_that_was_added(client):
    add(client)
    add(client, **TRAIN)

    response = client.get("/expenses")

    assert response.status_code == 200
    assert [e["title"] for e in response.json()] == ["Coffee", "Train ticket"]


def test_list_is_empty_to_begin_with(client):
    assert client.get("/expenses").json() == []


def test_filter_by_category(client):
    add(client)
    add(client, **TRAIN)

    body = client.get("/expenses", params={"category": "travel"}).json()

    assert [e["title"] for e in body] == ["Train ticket"]


def test_filter_by_category_ignores_case(client):
    add(client)

    assert len(client.get("/expenses", params={"category": "FOOD"}).json()) == 1


def test_filter_by_unknown_category_returns_empty_list(client):
    add(client)

    response = client.get("/expenses", params={"category": "yachts"})

    assert response.status_code == 200
    assert response.json() == []


# --- totals ------------------------------------------------------------------


def test_total_is_zero_when_there_are_no_expenses(client):
    assert client.get("/expenses/total").json()["total"] == 0


def test_total_sums_every_expense(client):
    add(client)
    add(client, **TRAIN)

    body = client.get("/expenses/total").json()

    assert body["total"] == 87.95  # 4.50 + 83.45, rounded to 2dp
    assert body["category"] is None
    assert body["count"] == 2


def test_total_by_category_only_sums_that_category(client):
    add(client)
    add(client, **TRAIN)
    add(client, title="Bagel", amount=3.0)

    body = client.get("/expenses/total", params={"category": "Food"}).json()

    assert body["total"] == 7.5
    assert body["category"] == "food"
    assert body["count"] == 2


# --- delete ------------------------------------------------------------------


def test_delete_returns_204_and_removes_the_expense(client):
    expense_id = add(client)["id"]

    assert client.delete(f"/expenses/{expense_id}").status_code == 204
    assert client.get("/expenses").json() == []


def test_delete_leaves_the_other_expenses_alone(client):
    keep = add(client)["id"]
    drop = add(client, **TRAIN)["id"]

    client.delete(f"/expenses/{drop}")

    assert [e["id"] for e in client.get("/expenses").json()] == [keep]


def test_delete_unknown_id_returns_404(client):
    response = client.delete("/expenses/nope")

    assert response.status_code == 404
    assert "nope" in response.json()["detail"]


# --- validation (pydantic returns 422 with a per-field message) ---------------


def test_negative_amount_is_rejected(client):
    response = client.post("/expenses", json={**COFFEE, "amount": -5})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "amount"


def test_zero_amount_is_rejected(client):
    assert client.post("/expenses", json={**COFFEE, "amount": 0}).status_code == 422


def test_missing_title_is_rejected(client):
    payload = {k: v for k, v in COFFEE.items() if k != "title"}

    assert client.post("/expenses", json=payload).status_code == 422


def test_blank_title_is_rejected(client):
    assert client.post("/expenses", json={**COFFEE, "title": "   "}).status_code == 422


def test_malformed_date_is_rejected(client):
    assert client.post("/expenses", json={**COFFEE, "date": "31-07-2026"}).status_code == 422


def test_non_numeric_amount_is_rejected(client):
    assert client.post("/expenses", json={**COFFEE, "amount": "free"}).status_code == 422


# --- persistence -------------------------------------------------------------


def test_expenses_survive_a_restart(client):
    add(client)

    # nothing cached in the process: read the JSON file back the way a fresh server would
    assert [e["title"] for e in store.load()] == ["Coffee"]


def test_a_corrupt_data_file_does_not_break_the_api(client):
    add(client)
    store._path().write_text("{not json", encoding="utf-8")

    assert client.get("/expenses").status_code == 200
