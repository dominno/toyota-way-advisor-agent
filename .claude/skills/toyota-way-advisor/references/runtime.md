# Use the optional local runtime

Python 3.10+ and the standard library are sufficient. Resolve the runtime relative to this installed skill folder: `scripts/advisor_runtime.py`. Resolve the template at `assets/case.template.json`. Do not depend on the original repository path.

```bash
python3 /path/to/toyota-way-advisor/scripts/advisor_runtime.py init /path/to/private/case.json
python3 /path/to/toyota-way-advisor/scripts/advisor_runtime.py check /path/to/private/case.json --gate recommendation
python3 /path/to/toyota-way-advisor/scripts/advisor_runtime.py record /path/to/private/case.json --gate experiment --trace /path/to/private/events.jsonl
python3 /path/to/toyota-way-advisor/scripts/advisor_runtime.py verify-trace /path/to/private/events.jsonl
```

Use `--help` to check the actual commands and `--version` to identify the installed runtime. [late-quotes.case.json](../assets/late-quotes.case.json) is a synthetic filled example that passes every gate; never present its data as real. `init` refuses to overwrite a file. Fill the case with actual evidence; the blank template intentionally fails later gates. Keep private case and trace files outside the source checkout.

## Interpret checks correctly

- `recommendation`: checks required case/evidence/claim/decision structure and references. It cannot verify that a document is genuine or that evidence supports a conclusion.
- `experiment`: adds required baseline and evidence references, direction, target, owner, metric, date, and stop rule. It does not execute or approve the experiment.
- `closure`: adds outcome structure and checks numerical consistency when a result is measured. `inconclusive` and `stopped` are valid conclusions; neither means improvement occurred.

Checks are independent: there is no enforced transition history, deadline scheduler, or approval identity. Exit code `0` means the requested structural check passed; `2` means violations; `1` means an input/storage/integrity failure. Never interpret any nonzero result as permission to proceed through a host's blocking integration.

`check` is read-only. `record` checks the case again and records pass or fail. Only say that a check was recorded after that command succeeds in writing. A valid JSON response is not by itself evidence of success: inspect the exit status and fields. Preserve an earlier user authorization without asking again; the runtime does not create or revoke authorization.

## Trace limits

The JSONL trace stores gate results, case ID, timestamp, case digest, violation codes, and a hash chain. It does not store the full case, concise rationale text, hidden reasoning, or tool-call spans. The case stores the decision summary; the digest identifies its exact content. Preserve the corresponding case snapshot separately if later reconstruction is needed.

The chain can reveal inconsistent edits to retained events. A writer can replace the whole chain or remove a valid suffix without detection unless a trusted external checkpoint exists. A passing integrity check proves neither authorship nor factual truth. This is a local gate journal, not OpenTelemetry or a tamper-proof audit service.

Use opaque IDs. Case records can still contain sensitive data; hashes are not encryption or anonymization. Do not send either file to external telemetry by default. If the file is locked or damaged, report the concrete problem and preserve the data instead of silently creating a clean replacement.
