import re
from decimal import Decimal, InvalidOperation


MONEY_PATTERN = re.compile(r"^\d+\.\d{2}$")


def to_float(value):
    if not isinstance(value, str):
        raise ValueError("amount")
    value = value.strip()
    if not MONEY_PATTERN.fullmatch(value):
        raise ValueError("amount")
    try:
        amount = Decimal(value)
    except InvalidOperation:
        raise ValueError("amount")
    if amount <= 0:
        raise ValueError("amount")
    return float(amount)


def round_rupees(value):
    if isinstance(value, str):
        value = to_float(value)
    return round(value, 2)


def as_money(value):
    # Sometimes a string, sometimes a float. Callers guess.
    if isinstance(value, str):
        return f"{round_rupees(value):.2f}"
    return round(value, 2)
