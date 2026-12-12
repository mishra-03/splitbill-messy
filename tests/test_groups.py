import os

from fastapi.testclient import TestClient

from app.main import create_app


def test_creates_a_group(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    response = client.post(
        "/groups",
        json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Friday dinner"


def test_stores_apostrophe_in_name(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    response = client.post(
        "/groups",
        json={"name": "O'Brien's dinner", "participants": ["O'Brien", "Asha"]},
    )
    assert response.status_code == 201
    group_id = response.json()["id"]
    assert response.json()["participants"] == ["O'Brien", "Asha"]
    expense = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "O'Brien",
            "amount": "10.00",
            "description": "O'Brien's meal",
            "participants": ["Asha"],
        },
    )
    assert expense.status_code == 201
    assert expense.json()["description"] == "O'Brien's meal"
    assert client.get(f"/groups/{group_id}/settlement").json()["transfers"] == [
        {"from": "Asha", "to": "O'Brien", "amount": "10.00"}
    ]


def test_rejects_blank_group_and_participant_names(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    blank_group = client.post(
        "/groups",
        json={"name": "  ", "participants": ["Asha"]},
    )
    blank_person = client.post(
        "/groups",
        json={"name": "Dinner", "participants": [" "]},
    )
    assert blank_group.status_code in (400, 422)
    assert blank_person.status_code in (400, 422)


def test_rejects_duplicate_and_missing_participants(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    duplicate = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["Asha", "Asha"]},
    )
    missing = client.post("/groups", json={"name": "Dinner"})
    assert duplicate.status_code in (400, 422)
    assert missing.status_code in (400, 422)


def test_reads_existing_group_and_reports_missing_group(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["O'Brien"]},
    )
    group_id = created.json()["id"]
    assert client.get(f"/groups/{group_id}").json()["participants"] == ["O'Brien"]
    assert client.get("/groups/999").status_code == 404


def test_rejects_expense_for_missing_group(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    response = client.post(
        "/groups/999/expenses",
        json={"payer": "Asha", "amount": "10.00"},
    )
    assert response.status_code == 404
