"""Creating a blank case record from the bundled template."""

import json

from .jsonio import parse_json


def new_case(template_text, suffix):
    """Return the template as a new case with the identifier case-<suffix>."""
    case = parse_json(template_text)
    case["case_id"] = "case-" + suffix
    return case


def format_case(case):
    return json.dumps(case, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
