"""Shared test paths. Importing this module makes the skill's runtime package importable."""

import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True  # keep __pycache__ out of the skill directory

ROOT = Path(__file__).resolve().parents[1]
SKILL_NAME = "toyota-way-advisor"
SKILL = ROOT / ".claude/skills" / SKILL_NAME
SCRIPTS = SKILL / "scripts"
SCRIPT = SCRIPTS / "advisor_runtime.py"
PACKAGE = "toyota_advisor"
EXAMPLE = SKILL / "assets/late-quotes.case.json"

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def sample():
    """The fictional example case, which passes every structural gate."""
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))
