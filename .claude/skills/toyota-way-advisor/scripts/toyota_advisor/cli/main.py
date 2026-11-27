"""Run one command. Exit codes: 0 passed, 2 gate violations, 1 read or execution error."""

from datetime import datetime, timezone
import sys
from uuid import uuid4

from ..adapters.filesystem import FileCaseStore, FileTraceStore, bundled_template, same_file
from ..core.jsonio import canonical
from ..core.trace import last_hash
from ..port import usecases
from .parser import build_parser

ERRORS = (OSError, ValueError, UnicodeError, OverflowError, RecursionError)


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return COMMANDS[args.command](args)
    except ERRORS as exc:
        print(canonical({"error": str(exc)}), file=sys.stderr)
        return 1


def _init(args):
    usecases.start_case(FileCaseStore(args.case), bundled_template(), uuid4().hex[:12])
    print(canonical({"created": str(args.case)}))
    return 0


def _check(args):
    _, result = usecases.check(FileCaseStore(args.case), args.gate)
    return _report(result)


def _record(args):
    case, result = usecases.check(FileCaseStore(args.case), args.gate)
    if same_file(args.case, args.trace):
        raise ValueError("Case and trace must be different files.")
    timestamp = datetime.now(timezone.utc).isoformat()
    event = usecases.record(case, result, FileTraceStore(args.trace), timestamp)
    result["event_hash"] = event["event_hash"]
    return _report(result)


def _verify_trace(args):
    if not args.trace.is_file():
        raise ValueError("Trace does not exist.")
    events = usecases.verify(FileTraceStore(args.trace))
    print(canonical({"valid": True, "events": len(events), "last_hash": last_hash(events)}))
    return 0


def _report(result):
    print(canonical(result))
    return 0 if result["allowed"] else 2


COMMANDS = {"init": _init, "check": _check, "record": _record, "verify-trace": _verify_trace}
