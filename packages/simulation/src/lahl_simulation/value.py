"""Transparent cost arithmetic; no unqualified throughput comparisons."""

from datetime import date
from decimal import Decimal, localcontext
from typing import Annotated, Literal

from pydantic import Field

from .economics import energy_cost
from .schemas import Schema


class CostScenario(Schema):
    purchase_price: Annotated[Decimal, Field(ge=0, le=1_000_000_000, decimal_places=12)]
    price_date: date
    currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
    average_watts: Annotated[Decimal, Field(ge=0, le=100_000, decimal_places=12)]
    hours: Annotated[Decimal, Field(ge=0, le=1_000_000, decimal_places=12)]
    tariff_per_kwh: Annotated[Decimal, Field(ge=0, le=100_000, decimal_places=12)]


class CostResult(Schema):
    purchase_price: Decimal
    price_date: date
    currency: str
    energy_kwh: Decimal
    energy_cost: Decimal
    total_cost: Decimal
    throughput_per_currency: None = None
    performance_status: Literal["qualified_comparable_evidence_unavailable"] = (
        "qualified_comparable_evidence_unavailable"
    )
    evidence: Literal["caller_supplied_scenario"] = "caller_supplied_scenario"


def ownership_cost(request: CostScenario) -> CostResult:
    """Purchase plus electricity for the stated period, excluding all other costs."""
    energy = energy_cost(
        average_watts=request.average_watts,
        hours=request.hours,
        tariff_per_kwh=request.tariff_per_kwh,
        currency=request.currency,
    )
    with localcontext() as context:
        context.prec = 64
        total = request.purchase_price + energy.cost
    return CostResult(
        purchase_price=request.purchase_price,
        price_date=request.price_date,
        currency=energy.currency,
        energy_kwh=energy.energy_kwh,
        energy_cost=energy.cost,
        total_cost=total,
    )
