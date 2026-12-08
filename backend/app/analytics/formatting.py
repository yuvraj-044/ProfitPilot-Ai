"""JSON-safe numeric formatting and division utilities for analytics modules."""

import math
from typing import Any


def safe_float(value: Any, default: float = 0.0) -> float:
    """Convert numeric scalar to finite Python float, returning default on NaN/Inf/None."""
    if value is None:
        return default
    try:
        num = float(value)
    except (TypeError, ValueError):
        return default
    if math.isnan(num) or math.isinf(num):
        return default
    return num


def safe_round(value: Any, decimals: int = 2, default: float = 0.0) -> float:
    """Round a scalar safely to finite Python float."""
    return round(safe_float(value, default=default), decimals)


def safe_int(value: Any, default: int = 0) -> int:
    """Convert numeric scalar to Python int safely."""
    if value is None:
        return default
    try:
        num = float(value)
    except (TypeError, ValueError):
        return default
    if math.isnan(num) or math.isinf(num):
        return default
    return int(num)


def safe_divide(
    numerator: Any,
    denominator: Any,
    *,
    decimals: int = 2,
    default: float = 0.0,
) -> float:
    """Divide safely without ZeroDivisionError, NaN, or Infinity."""
    num = safe_float(numerator, default=0.0)
    den = safe_float(denominator, default=0.0)
    if den == 0.0:
        return default
    return round(num / den, decimals)


def safe_pct(
    part: Any,
    whole: Any,
    *,
    decimals: int = 2,
    default: float = 0.0,
) -> float:
    """Compute percentage (part / whole * 100) safely."""
    num = safe_float(part, default=0.0)
    den = safe_float(whole, default=0.0)
    if den == 0.0:
        return default
    return round((num / den) * 100.0, decimals)
