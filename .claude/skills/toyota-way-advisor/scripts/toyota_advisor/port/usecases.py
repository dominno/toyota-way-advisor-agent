"""Use cases: check a gate, record its result, verify a journal and start a case."""

from ..core.gates import gate_result
from ..core.jsonio import parse_json
from ..core.records import format_case, new_case
from ..core.trace import encode_event, new_event, parse_events
from .storage import CaseStore, TraceStore


def check(store: CaseStore, gate):
    """Return (case, gate result) for the stored record; never writes."""
    case = parse_json(store.read_text())
    return case, gate_result(case, gate)


def record(case, result, trace: TraceStore, timestamp):
    """Append result to a verified journal under its writer lock and return the new event."""
    with trace.lock():
        events = parse_events(trace.read())
        event = new_event(events, case, result, timestamp)
        trace.append(encode_event(event))
    return event


def verify(trace: TraceStore):
    """Return the journal's events after checking its format and hash links."""
    return parse_events(trace.read())


def start_case(store: CaseStore, template_text, suffix):
    store.create(format_case(new_case(template_text, suffix)))
