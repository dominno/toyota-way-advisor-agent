"""Structural gates for a case record: completeness and internal consistency, never truth."""

from .values import finite, has_text, valid_date

GATE_VERSION = "1.0"
GATES = ("recommendation", "experiment", "closure")
MODES = ("diagnose", "decide", "review", "improve")
EVIDENCE_KINDS = ("observed", "reported", "document", "measurement")
CLAIM_STATUSES = ("observed", "reported", "hypothesis")
DIRECTIONS = ("increase", "decrease")
OUTCOME_STATUSES = ("target_met", "target_not_met", "inconclusive", "stopped")


class _Report:
    """Collects violations in the order they are found."""

    def __init__(self):
        self.violations = []

    def issue(self, code, path, message):
        self.violations.append({"code": code, "path": path, "message": message})

    def text_fields(self, obj, names, prefix):
        for name in names:
            if not has_text(obj.get(name)):
                self.issue("required_text", f"{prefix}{name}", "Provide non-empty text.")

    def object_field(self, obj, name):
        value = obj.get(name)
        if not isinstance(value, dict):
            self.issue("invalid_object", name, "Provide an object.")
            return {}
        return value

    def list_field(self, obj, name, prefix=""):
        value = obj.get(name)
        if not isinstance(value, list):
            self.issue("invalid_list", prefix + name, "Provide a list.")
            return []
        return value

    def references(self, value, path, known, required=False):
        if not isinstance(value, list):
            self.issue("invalid_references", path, "Provide a list of evidence IDs.")
            return
        if required and not value:
            self.issue("evidence_required", path, "Link at least one evidence record.")
        seen = set()
        for ref in value:
            if not isinstance(ref, str) or ref not in known:
                self.issue("unknown_evidence", path, "An evidence reference does not exist.")
            elif ref in seen:
                self.issue("duplicate_reference", path, "Do not repeat evidence IDs.")
            else:
                seen.add(ref)


def validate_case(case, gate):
    """Return violations without mutating the case or asserting its truth."""
    if gate not in GATES:
        raise ValueError(f"Unknown gate: {gate}")
    report = _Report()
    if not isinstance(case, dict):
        report.issue("invalid_case", "$", "The case must be a JSON object.")
        return report.violations
    _check_header(report, case)
    evidence_ids = _check_evidence(report, case)
    _check_claims(report, case, evidence_ids)
    _check_decision(report, case)
    if gate in ("experiment", "closure"):
        experiment = _check_experiment(report, case, evidence_ids)
        if gate == "closure":
            _check_outcome(report, case, experiment, evidence_ids)
    return report.violations


def gate_result(case, gate):
    violations = validate_case(case, gate)
    return {"gate": gate, "gate_version": GATE_VERSION, "allowed": not violations, "violations": violations}


def _check_header(report, case):
    if type(case.get("schema_version")) is not int or case["schema_version"] != 1:
        report.issue("unsupported_schema", "schema_version", "Expected integer 1.")
    report.text_fields(case, ("case_id", "title", "problem", "goal"), "")
    if case.get("mode") not in MODES:
        report.issue("invalid_mode", "mode", "Choose diagnose, decide, review, or improve.")


def _check_evidence(report, case):
    evidence_ids = set()
    for i, evidence in enumerate(report.list_field(case, "evidence")):
        path = f"evidence[{i}]."
        if not isinstance(evidence, dict):
            report.issue("invalid_object", path[:-1], "Provide an evidence object.")
            continue
        report.text_fields(evidence, ("id", "source", "summary"), path)
        eid = evidence.get("id")
        if has_text(eid):
            if eid in evidence_ids:
                report.issue("duplicate_id", path + "id", "Evidence IDs must be unique.")
            evidence_ids.add(eid)
        if not valid_date(evidence.get("date")):
            report.issue("invalid_date", path + "date", "Use a valid YYYY-MM-DD date.")
        if evidence.get("kind") not in EVIDENCE_KINDS:
            report.issue("invalid_evidence_kind", path + "kind",
                         "Choose observed, reported, document, or measurement.")
    return evidence_ids


def _check_claims(report, case, evidence_ids):
    claim_ids = set()
    grounded_claims = 0
    for i, claim in enumerate(report.list_field(case, "claims")):
        path = f"claims[{i}]."
        if not isinstance(claim, dict):
            report.issue("invalid_object", path[:-1], "Provide a claim object.")
            continue
        report.text_fields(claim, ("id", "text"), path)
        cid = claim.get("id")
        if has_text(cid):
            if cid in claim_ids:
                report.issue("duplicate_id", path + "id", "Claim IDs must be unique.")
            claim_ids.add(cid)
        status = claim.get("status")
        if status not in CLAIM_STATUSES:
            report.issue("invalid_claim_status", path + "status", "Choose observed, reported, or hypothesis.")
        refs = claim.get("evidence_ids")
        report.references(refs, path + "evidence_ids", evidence_ids, status != "hypothesis")
        if status in ("observed", "reported") and isinstance(refs, list) and refs and all(
            isinstance(ref, str) and ref in evidence_ids for ref in refs
        ):
            grounded_claims += 1
    if not grounded_claims:
        report.issue("grounded_claim_required", "claims",
                     "Include at least one observed or reported claim linked to evidence; "
                     "a user's report may be recorded honestly as reported.")


def _check_decision(report, case):
    decision = report.object_field(case, "decision")
    report.text_fields(decision, ("recommendation", "rationale", "limitations"), "decision.")
    alternatives = report.list_field(decision, "alternatives", "decision.")
    if not alternatives or not all(has_text(item) for item in alternatives):
        report.issue("alternative_required", "decision.alternatives",
                     "Describe at least one alternative, including no change if relevant.")


def _check_experiment(report, case, evidence_ids):
    experiment = report.object_field(case, "experiment")
    report.text_fields(experiment, ("description", "owner", "metric", "unit", "stop_rule"), "experiment.")
    report.references(experiment.get("baseline_evidence_ids"), "experiment.baseline_evidence_ids",
                      evidence_ids, required=True)
    if not valid_date(experiment.get("review_date")):
        report.issue("invalid_date", "experiment.review_date", "Use a valid YYYY-MM-DD review date.")
    direction = experiment.get("direction")
    if direction not in DIRECTIONS:
        report.issue("invalid_direction", "experiment.direction", "Choose increase or decrease.")
    for name in ("baseline", "target"):
        if not finite(experiment.get(name)):
            report.issue("finite_number_required", "experiment." + name,
                         "Provide a finite number, not a boolean.")
    baseline, target = experiment.get("baseline"), experiment.get("target")
    if finite(baseline) and finite(target) and direction in DIRECTIONS:
        better = target > baseline if direction == "increase" else target < baseline
        if not better:
            report.issue("target_direction", "experiment.target",
                         "The target must improve on the baseline in the stated direction.")
    return experiment


def _check_outcome(report, case, experiment, evidence_ids):
    outcome = report.object_field(case, "outcome")
    report.text_fields(outcome, ("summary", "limitations"), "outcome.")
    status = outcome.get("status")
    if status not in OUTCOME_STATUSES:
        report.issue("invalid_outcome_status", "outcome.status",
                     "Choose target_met, target_not_met, inconclusive, or stopped.")
    measured = status in ("target_met", "target_not_met")
    report.references(outcome.get("evidence_ids"), "outcome.evidence_ids", evidence_ids, measured)
    result = outcome.get("result")
    if (measured or result is not None) and not finite(result):
        report.issue("finite_number_required", "outcome.result",
                     "Measured outcomes require a finite numeric result.")
    target, direction = experiment.get("target"), experiment.get("direction")
    if measured and finite(result) and finite(target) and direction in DIRECTIONS:
        met = result >= target if direction == "increase" else result <= target
        if (status == "target_met") != met:
            report.issue("outcome_mismatch", "outcome.status",
                         "The outcome status disagrees with the recorded target and result.")
