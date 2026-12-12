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
        json={"name": "Dinner", "participants": ["O'Brien", "Asha"]},
    )
    assert response.status_code == 201
    assert response.json()["participants"] == ["O'Brien", "Asha"]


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
