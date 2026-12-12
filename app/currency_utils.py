import math
import re
from decimal import Decimal

MONEY_PATTERN = re.compile(r"^\d+\.\d{2}$")


def to_float(value):
    if not isinstance(value, str):
        raise ValueError("amount")
    value = value.strip()
    if not MONEY_PATTERN.fullmatch(value):
        raise ValueError("amount")
    amount = Decimal(value)
    if amount <= 0:
        raise ValueError("amount")
    converted = float(amount)
    if not math.isfinite(converted):
        raise ValueError("amount")
    return converted


def round_rupees(value):
    if isinstance(value, str):
        value = to_float(value)
    return round(value, 2)


def as_money(value):
    return f"{round_rupees(value):.2f}"
