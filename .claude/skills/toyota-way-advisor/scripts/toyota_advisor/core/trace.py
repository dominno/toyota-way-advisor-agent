"""The hash-linked journal of gate results: building and verifying version 1 events."""

import re

from .gates import GATE_VERSION, GATES
from .jsonio import canonical, digest, parse_json
from .values import has_text

ZERO_HASH = "0" * 64
EVENT_VERSION = 1
EVENT_FIELDS = frozenset({
    "event_version", "sequence", "timestamp", "gate_version", "gate", "case_id", "case_digest", "allowed",
    "violation_codes", "previous_hash", "event_hash",
})


def parse_events(raw):
    """Verify and return the events in raw journal bytes; None (no journal yet) is an empty journal."""
    if not raw:
        return []
    if not raw.endswith(b"\n"):
        raise ValueError("Trace is truncated: its final newline is missing.")
    events, previous = [], ZERO_HASH
    for line in raw.decode("utf-8").splitlines():
        event = parse_json(line)
        _check_event(event, len(events) + 1, previous)
        previous = event["event_hash"]
        events.append(event)
    return events


def last_hash(events):
    return events[-1]["event_hash"] if events else ZERO_HASH


def new_event(events, case, result, timestamp):
    """Return the event that records result for case after the verified events."""
    case_id = case["case_id"] if isinstance(case, dict) and has_text(case.get("case_id")) else "invalid-case"
    event = {
        "event_version": EVENT_VERSION,
        "sequence": len(events) + 1,
        "timestamp": timestamp,
        "gate_version": GATE_VERSION,
        "gate": result["gate"],
        "case_id": case_id,
        "case_digest": digest(case),
        "allowed": result["allowed"],
        "violation_codes": sorted({v["code"] for v in result["violations"]}),
        "previous_hash": last_hash(events),
    }
    event["event_hash"] = digest(event)
    return event


def encode_event(event):
    return (canonical(event) + "\n").encode("utf-8")


def _check_event(event, sequence, previous):
    if not isinstance(event, dict) or set(event) != EVENT_FIELDS:
        raise ValueError("Trace event fields do not match version 1.")
    if type(event["sequence"]) is not int or event["sequence"] != sequence:
        raise ValueError("Trace sequence is invalid.")
    if type(event["event_version"]) is not int or event["event_version"] != EVENT_VERSION:
        raise ValueError("Unsupported trace event version.")
    if type(event["allowed"]) is not bool or event["gate"] not in GATES:
        raise ValueError("Trace decision or gate is invalid.")
    codes = event["violation_codes"]
    if not isinstance(codes, list) or not all(has_text(code) for code in codes):
        raise ValueError("Trace violation codes are invalid.")
    if event["allowed"] != (not codes):
        raise ValueError("Trace result and violation codes disagree.")
    if not all(has_text(event[key]) for key in ("case_id", "timestamp", "gate_version")):
        raise ValueError("Trace metadata is invalid.")
    for key in ("case_digest", "previous_hash", "event_hash"):
        if not isinstance(event[key], str) or not re.fullmatch(r"[a-f0-9]{64}", event[key]):
            raise ValueError("Trace hash format is invalid.")
    body = {key: value for key, value in event.items() if key != "event_hash"}
    if event["previous_hash"] != previous or event["event_hash"] != digest(body):
        raise ValueError("Trace integrity check failed.")
