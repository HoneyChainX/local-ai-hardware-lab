"""Explicit scenario arithmetic, not measured device power or financial forecasts."""

from dataclasses import dataclass
from decimal import Decimal, localcontext


@dataclass(frozen=True)
class EnergyCost:
    energy_kwh: Decimal
    cost: Decimal
    currency: str


def _bounded(value: Decimal, name: str, maximum: Decimal) -> None:
    if not isinstance(value, Decimal) or not value.is_finite() or not 0 <= value <= maximum:
        raise ValueError(f"{name} must be a finite Decimal between 0 and {maximum}")
    if value.as_tuple().exponent < -12:
        raise ValueError(f"{name} supports at most 12 decimal places")


def energy_cost(
    *,
    average_watts: Decimal,
    hours: Decimal,
    tariff_per_kwh: Decimal,
    currency: str,
) -> EnergyCost:
    """Compute kWh and cost from caller-supplied average system power and tariff."""
    _bounded(average_watts, "average_watts", Decimal("100000"))
    _bounded(hours, "hours", Decimal("1000000"))
    _bounded(tariff_per_kwh, "tariff_per_kwh", Decimal("100000"))
    if len(currency) != 3 or not currency.isascii() or not currency.isalpha():
        raise ValueError("currency must be a three-letter currency code")
    with localcontext() as context:
        context.prec = 64
        energy = average_watts * hours / Decimal(1000)
        cost = energy * tariff_per_kwh
    return EnergyCost(energy, cost, currency.upper())
