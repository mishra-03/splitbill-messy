import os

from fastapi.testclient import TestClient

from app.main import create_app


def test_stores_an_expense(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post("/groups", json={"name": "Trip", "participants": ["Asha", "Dev"]})
    group_id = created.json()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50.00", "description": "cab"},
    )
    assert response.status_code == 201
    assert response.json()["payer"] == "Asha"


def test_splits_leftover_rupees_to_earlier_names(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    group_id = created.json()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "100.00",
            "description": "dinner",
            "participants": ["Dev", "Rhea", "Asha"],
        },
    )
    assert response.status_code == 201
    settlement = client.get(f"/groups/{group_id}/settlement")
    assert settlement.status_code == 200
    assert settlement.json()["transfers"] == [
        {"from": "Dev", "to": "Asha", "amount": "34.00"},
        {"from": "Rhea", "to": "Asha", "amount": "33.00"},
    ]


def test_expense_without_participants_uses_group_order(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["Asha", "Dev", "Rhea"]},
    )
    group_id = created.json()["id"]
    expense = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "30.00", "description": "food"},
    )
    assert expense.status_code == 201
    assert expense.json()["participants"] == ["Asha", "Dev", "Rhea"]


def test_rejects_unknown_payer_and_bad_amount(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["Asha", "Dev"]},
    )
    group_id = created.json()["id"]
    unknown = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Rhea", "amount": "10.00", "description": "food"},
    )
    bad_amount = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "ten", "description": "food"},
    )
    assert unknown.status_code in (400, 422)
    assert bad_amount.status_code in (400, 422)


def test_self_expense_creates_no_transfer(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Solo", "participants": ["Asha"]},
    )
    group_id = created.json()["id"]
    client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "12.00",
            "description": "coffee",
            "participants": ["Asha"],
        },
    )
    settlement = client.get(f"/groups/{group_id}/settlement")
    assert settlement.json() == {"transfers": []}


def test_missing_group_is_not_found(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    assert client.get("/groups/999/settlement").status_code == 404
