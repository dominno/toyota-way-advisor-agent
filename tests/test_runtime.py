"""Behavioral regression tests for the local structural gate and audit log."""

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from support import SCRIPT, sample
from toyota_advisor.adapters import filesystem
from toyota_advisor.adapters.filesystem import FileTraceStore
from toyota_advisor.core import gates
from toyota_advisor.core.jsonio import parse_json
from toyota_advisor.port import usecases


def read_trace(path):
    return usecases.verify(FileTraceStore(path))


class GateTests(unittest.TestCase):
    def violations(self, case, gate="recommendation"):
        return {v["code"] for v in gates.validate_case(case, gate)}

    def test_example_passes_all_structural_gates_without_claiming_success(self):
        case = sample()
        for gate in gates.GATES:
            with self.subTest(gate=gate):
                self.assertEqual([], gates.validate_case(case, gate))
        self.assertEqual("inconclusive", case["outcome"]["status"])

    def test_empty_claims_or_hypotheses_only_do_not_ground_recommendation(self):
        case = sample()
        case["claims"] = []
        self.assertIn("grounded_claim_required", self.violations(case))
        case["claims"] = [{"id": "guess", "text": "A guess", "status": "hypothesis", "evidence_ids": []}]
        self.assertIn("grounded_claim_required", self.violations(case))

    def test_evidence_requires_descriptive_summary(self):
        case = sample()
        case["evidence"][0]["summary"] = " "
        self.assertIn("required_text", self.violations(case))

    def test_asserted_claims_need_existing_unique_evidence_refs(self):
        for refs, expected in (([], "evidence_required"), (["missing"], "unknown_evidence"), ([{}], "unknown_evidence"), (["sample-baseline", "sample-baseline"], "duplicate_reference")):
            with self.subTest(refs=refs):
                case = sample()
                case["claims"][0]["evidence_ids"] = refs
                self.assertIn(expected, self.violations(case))

    def test_duplicate_evidence_ids_are_rejected(self):
        case = sample()
        case["evidence"].append(copy.deepcopy(case["evidence"][0]))
        self.assertIn("duplicate_id", self.violations(case))

    def test_experiment_requires_baseline_provenance(self):
        for refs, expected in (([], "evidence_required"), (["absent"], "unknown_evidence")):
            case = sample()
            case["experiment"]["baseline_evidence_ids"] = refs
            self.assertIn(expected, self.violations(case, "experiment"))

    def test_boolean_non_finite_and_misdirected_targets_are_rejected(self):
        for value in (True, float("nan"), float("inf"), "1"):
            with self.subTest(value=value):
                case = sample()
                case["experiment"]["target"] = value
                self.assertIn("finite_number_required", self.violations(case, "experiment"))
        case = sample()
        case["experiment"]["target"] = 4
        self.assertIn("target_direction", self.violations(case, "experiment"))

    def test_measured_outcome_requires_evidence_and_agrees_with_target(self):
        case = sample()
        case["outcome"].update(status="target_met", result=2, evidence_ids=[])
        codes = self.violations(case, "closure")
        self.assertIn("outcome_mismatch", codes)
        self.assertIn("evidence_required", codes)
        case["outcome"].update(status="target_not_met", evidence_ids=["sample-baseline"])
        self.assertEqual([], gates.validate_case(case, "closure"))

    def test_invalid_types_fail_as_violations(self):
        for case in (None, [], "case", 3):
            self.assertIn("invalid_case", self.violations(case))
        for key in ("claims", "evidence", "decision", "experiment", "outcome"):
            case = sample()
            case[key] = None
            self.assertTrue(gates.validate_case(case, "closure"), key)

    def test_duplicate_json_keys_and_non_finite_overflow_are_rejected(self):
        for raw in ('{"title":"a","title":"b"}', '{"number":NaN}', '{"number":Infinity}', '{"number":1e999}'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    parse_json(raw)


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "events.jsonl"
        self.case = sample()

    def append(self):
        result = gates.gate_result(self.case, "recommendation")
        return usecases.record(self.case, result, FileTraceStore(self.path), "2026-11-27T00:00:00+00:00")

    def test_records_acceptance_and_denial_and_binds_case_snapshot(self):
        first = self.append()
        self.case["decision"]["recommendation"] = ""
        second = self.append()
        self.assertTrue(first["allowed"])
        self.assertFalse(second["allowed"])
        self.assertNotEqual(first["case_digest"], second["case_digest"])
        self.assertEqual(first["event_hash"], second["previous_hash"])
        self.assertEqual(2, len(read_trace(self.path)))
        raw = self.path.read_text()
        self.assertNotIn(self.case["problem"], raw)
        self.assertNotIn(self.case["decision"]["rationale"], raw)

    def test_modified_record_and_partial_append_fail_closed(self):
        self.append()
        original = self.path.read_bytes()
        self.path.write_bytes(original.replace(b'"allowed":true', b'"allowed":false'))
        with self.assertRaises(ValueError):
            read_trace(self.path)
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.append()
        self.assertEqual(before, self.path.read_bytes())
        self.path.write_bytes(original[:-1])
        with self.assertRaises(ValueError):
            read_trace(self.path)

    def test_active_writer_lock_prevents_competing_append(self):
        lock = self.path.with_name(self.path.name + ".lock")
        lock.write_text("another writer")
        with self.assertRaisesRegex(ValueError, "locked"):
            self.append()
        self.assertFalse(self.path.exists())
        self.assertTrue(lock.exists())

    def test_overlapping_writers_cannot_both_enter_the_append(self):
        entered, release = threading.Event(), threading.Event()
        original_read = FileTraceStore.read
        errors = []

        def paused_read(store):
            entered.set()
            if not release.wait(timeout=5):
                raise RuntimeError("test writer timed out")
            return original_read(store)

        def first_writer():
            try:
                self.append()
            except Exception as exc:
                errors.append(exc)

        with patch.object(FileTraceStore, "read", autospec=True, side_effect=paused_read):
            worker = threading.Thread(target=first_writer)
            worker.start()
            try:
                self.assertTrue(entered.wait(timeout=5))
                with self.assertRaisesRegex(ValueError, "locked"):
                    self.append()
            finally:
                release.set()
                worker.join(timeout=5)
        self.assertFalse(worker.is_alive())
        self.assertEqual([], errors)
        self.append()
        self.assertEqual([1, 2], [e["sequence"] for e in read_trace(self.path)])

    def test_valid_tail_removal_is_not_detected_without_external_checkpoint(self):
        self.append()
        first = self.path.read_bytes()
        self.append()
        self.path.write_bytes(first)
        self.assertEqual(1, len(read_trace(self.path)))

    @unittest.skipUnless(hasattr(os, "symlink"), "symlinks unavailable")
    def test_trace_symlink_is_refused(self):
        target = self.path.parent / "other.txt"
        target.write_text("")
        self.path.symlink_to(target)
        with self.assertRaises((ValueError, OSError)):
            self.append()
        self.assertEqual("", target.read_text())

    def test_failed_storage_never_reports_success_and_releases_lock(self):
        with patch.object(filesystem.os, "fsync", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                self.append()
        self.assertFalse(self.path.with_name(self.path.name + ".lock").exists())


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)

    def test_init_never_overwrites_existing_case(self):
        path = self.dir / "case.json"
        result = self.run_cli("init", path)
        self.assertEqual(0, result.returncode, result.stderr)
        content = path.read_bytes()
        result = self.run_cli("init", path)
        self.assertEqual(1, result.returncode)
        self.assertEqual(content, path.read_bytes())
        self.assertEqual(f"Case already exists; left unchanged: {path}", json.loads(result.stderr)["error"])
        self.assertEqual([path], list(self.dir.iterdir()))  # no temporary file is left behind
        result = self.run_cli("check", path, "--gate", "recommendation")
        self.assertEqual(2, result.returncode)
        self.assertFalse(json.loads(result.stdout)["allowed"])

    def test_cli_records_and_verifies_real_trace(self):
        path = self.dir / "case.json"
        path.write_text(json.dumps(sample()), encoding="utf-8")
        trace = self.dir / "events.jsonl"
        result = self.run_cli("record", path, "--gate", "experiment", "--trace", trace)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("event_hash", json.loads(result.stdout))
        result = self.run_cli("verify-trace", trace)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(1, json.loads(result.stdout)["events"])

    def test_parse_error_cannot_create_success_trace(self):
        path = self.dir / "case.json"
        path.write_text('{"case_id":"a","case_id":"b"}')
        trace = self.dir / "events.jsonl"
        result = self.run_cli("record", path, "--gate", "recommendation", "--trace", trace)
        self.assertEqual(1, result.returncode)
        self.assertFalse(trace.exists())

    def test_same_case_and_trace_hardlink_is_refused(self):
        path = self.dir / "case.json"
        path.write_text(json.dumps(sample()), encoding="utf-8")
        trace = self.dir / "linked.jsonl"
        try:
            os.link(path, trace)
        except OSError:
            self.skipTest("filesystem does not support hardlinks")
        original = path.read_bytes()
        result = self.run_cli("record", path, "--gate", "recommendation", "--trace", trace)
        self.assertEqual(1, result.returncode)
        self.assertEqual(original, path.read_bytes())


if __name__ == "__main__":
    unittest.main()
