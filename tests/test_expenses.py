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


def test_payer_listed_first_keeps_the_leftover_rupee(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["Asha", "Dev", "Rhea"]},
    )
    group_id = created.json()["id"]
    client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "100.00",
            "description": "dinner",
            "participants": ["Asha", "Dev", "Rhea"],
        },
    )
    settlement = client.get(f"/groups/{group_id}/settlement")
    assert settlement.json()["transfers"] == [
        {"from": "Dev", "to": "Asha", "amount": "33.00"},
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
        json={"payer": "Asha", "amount": "10.999", "description": "food"},
    )
    assert unknown.status_code in (400, 422)
    assert bad_amount.status_code in (400, 422)
    assert bad_amount.status_code != 500


def test_rejects_invalid_expense_participants_and_description(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["Asha", "Dev"]},
    )
    group_id = created.json()["id"]
    invalid_payloads = [
        {"payer": " ", "amount": "10.00"},
        {"payer": "Asha", "amount": "10.00", "description": 5},
        {"payer": "Asha", "amount": "10.00", "participants": []},
        {"payer": "Asha", "amount": "10.00", "participants": "Dev"},
        {"payer": "Asha", "amount": "10.00", "participants": ["Rhea"]},
        {"payer": "Asha", "amount": "10.00", "participants": ["Dev", "Dev"]},
    ]
    for payload in invalid_payloads:
        response = client.post(f"/groups/{group_id}/expenses", json=payload)
        assert response.status_code in (400, 422)


def test_summary_endpoint_formats_settlement_and_empty_state(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    monkeypatch.setenv("SPLITBILL_CURRENCY", "₹")
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["Dev", "Asha"]},
    )
    group_id = created.json()["id"]
    empty_summary = client.get(f"/groups/{group_id}/summary")
    assert empty_summary.json() == {"summary": "Dinner is settled"}
    client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "10.00",
            "description": "food",
            "participants": ["Dev"],
        },
    )
    summary = client.get(f"/groups/{group_id}/summary")
    assert summary.json() == {"summary": "Dinner | Dev pays Asha ₹ 10.00"}


def test_missing_group_summary_returns_not_found(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    assert client.get("/groups/999/summary").status_code == 404


def test_amount_with_paise_remains_exact_in_settlement(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["Dev", "Asha"]},
    )
    group_id = created.json()["id"]
    client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "10.50",
            "description": "food",
            "participants": ["Dev", "Asha"],
        },
    )
    settlement = client.get(f"/groups/{group_id}/settlement")
    assert settlement.json()["transfers"] == [
        {"from": "Dev", "to": "Asha", "amount": "5.25"}
    ]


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
