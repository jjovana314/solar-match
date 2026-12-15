from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def to_cents(value: Decimal) -> Decimal:
    """Round to 2 decimal places, half away from zero (same as PostgreSQL's round())."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def price_per_watt(total_price: Decimal, system_size_kw: Decimal) -> Decimal:
    """$21,000 for 7.5 kW -> 21000 / 7500 W -> 2.80."""
    return to_cents(total_price / (system_size_kw * 1000))
