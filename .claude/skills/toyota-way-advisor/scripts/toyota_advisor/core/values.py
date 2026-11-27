"""Small value predicates shared by the gates and the journal."""

import math
import re
from datetime import date


def finite(value):
    """True for an int or finite float; booleans are not numbers here."""
    return type(value) is int or (type(value) is float and math.isfinite(value))


def has_text(value):
    return isinstance(value, str) and bool(value.strip())


def valid_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False
