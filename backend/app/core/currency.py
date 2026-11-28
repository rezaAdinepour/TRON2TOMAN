"""Currency helpers shared across the backend."""

from __future__ import annotations

from decimal import Decimal
from enum import Enum

RIAL_PER_TOMAN = Decimal(10)


class FiatUnit(str, Enum):
    IRR = "IRR"
    TOMAN = "TOMAN"


def to_toman(amount: Decimal, unit: FiatUnit | str) -> Decimal:
    """Normalise an Iranian amount (Rial or Toman) to Toman."""
    unit = FiatUnit(unit)
    return amount / RIAL_PER_TOMAN if unit is FiatUnit.IRR else amount


def to_decimal(value: str | float | int | Decimal) -> Decimal:
    """Parse a number that may contain thousands separators."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, str):
        value = value.replace(",", "").replace("٬", "").strip()
    return Decimal(str(value))
