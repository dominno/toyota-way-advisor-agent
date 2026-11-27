"""The advisor_runtime command-line interface."""

import argparse
from pathlib import Path

from .. import VERSION
from ..core.gates import GATES

DESCRIPTION = (
    "Validate advisor case records and append a local, hash-linked audit trail. "
    "This is a structural gate, not a truth checker, permission service or LLM runner."
)


def build_parser():
    parser = argparse.ArgumentParser(prog="advisor_runtime.py", description=DESCRIPTION)
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="Create a blank case without overwriting an existing file.")
    init.add_argument("case", type=Path)
    for command in ("check", "record"):
        suffix = " and record its result." if command == "record" else "."
        sub = commands.add_parser(command, help="Check a gate" + suffix)
        sub.add_argument("case", type=Path)
        sub.add_argument("--gate", choices=GATES, required=True)
        if command == "record":
            sub.add_argument("--trace", type=Path, required=True)
    verify = commands.add_parser("verify-trace", help="Verify local hash-chain integrity, not authorship or truth.")
    verify.add_argument("trace", type=Path)
    return parser
