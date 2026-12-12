import pytest

from app.config import currency_label, database_path
from app.currency_utils import as_money, round_rupees, to_float
from app.exceptions import swallow
from app.models import expense_payload, group_payload, transfer_payload
from app.routes_expenses import _check_expense
from app.routes_groups import _require_name


def test_config_reads_environment_and_defaults(monkeypatch):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    monkeypatch.delenv("DB_PATH", raising=False)
    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)
    assert database_path() == "splitbill.db"
    assert currency_label() == "Rs"
    monkeypatch.setenv("DB_PATH", "/tmp/splitbill.db")
    monkeypatch.setenv("SPLITBILL_CURRENCY", "₹")
    assert database_path() == "/tmp/splitbill.db"
    assert currency_label() == "₹"
    monkeypatch.setenv("SPLITBILL_DB", "/tmp/override.db")
    assert database_path() == "/tmp/override.db"


def test_currency_helpers_validate_and_format_amounts():
    assert to_float("10.50") == 10.5
    assert round_rupees("10.50") == 10.5
    assert round_rupees(10.506) == 10.51
    assert as_money("10.50") == "10.50"
    oversized = f"{'9' * 400}.00"
    for value in ("10.999", "-1.00", "0.00", "Rs 10.00", 10, oversized):
        with pytest.raises(ValueError):
            to_float(value)


def test_payload_helpers_copy_participants():
    participants = ["Asha"]
    group = group_payload(1, "Dinner", participants)
    expense = expense_payload(2, "Asha", "10.00", "food", participants)
    transfer = transfer_payload("Dev", "Asha", "10.00")
    participants.append("Dev")
    assert group == {"id": 1, "name": "Dinner", "participants": ["Asha"]}
    assert expense["participants"] == ["Asha"]
    assert transfer == {"from": "Dev", "to": "Asha", "amount": "10.00"}


def test_validation_helpers_reject_invalid_shapes_and_accept_valid_data():
    with pytest.raises(ValueError):
        _require_name([])
    with pytest.raises(ValueError):
        _check_expense([], ["Asha"])
    assert _require_name({"name": " Dinner ", "participants": [" Asha "]}) == (
        "Dinner",
        ["Asha"],
    )
    assert _check_expense(
        {"payer": "Asha", "amount": "10.00", "description": None},
        ["Asha"],
    ) == ("Asha", "10.00", "", ["Asha"])


def test_swallow_maps_known_and_unexpected_errors():
    def raise_error(error):
        def action():
            raise error

        return action

    missing = swallow(raise_error(LookupError("missing")))()
    invalid = swallow(raise_error(ValueError("invalid")))()
    unexpected = swallow(raise_error(RuntimeError("failure")))()
    assert missing.status_code == 404
    assert invalid.status_code == 422
    assert unexpected.status_code == 500
