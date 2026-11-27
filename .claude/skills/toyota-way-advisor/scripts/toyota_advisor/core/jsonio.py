"""Canonical JSON encoding, SHA-256 digests and strict parsing."""

import hashlib
import json
import math


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError(f"Non-finite JSON number: {value}")


def _finite_float(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("JSON number exceeds the finite floating-point range.")
    return number


def parse_json(text):
    """Parse JSON, rejecting duplicate keys and non-finite numbers."""
    return json.loads(text, object_pairs_hook=_unique_pairs, parse_constant=_reject_constant,
                      parse_float=_finite_float)
