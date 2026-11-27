# Local gates and case history

The advisor also works as a standalone set of instructions. The optional `advisor_runtime.py` module adds executable checks for case-record completeness and a journal of those check results. It requires Python 3.10+ and uses only the standard library. It does not run a model, retrieve data from the network or execute recommended actions.

When using the Claude Code subagent, the **parent session or the user** runs these commands. The subagent has reading and research tools, with no shell or file-write tool, and returns proposed record content or missing information to its caller. A recommendation in its response does not mean a gate has run. See the [Claude Code integration](claude-code.md#what-the-subagent-does).

The sources of truth for this contract are the [runtime package](../.claude/skills/toyota-way-advisor/scripts/toyota_advisor/), [template](../.claude/skills/toyota-way-advisor/assets/case.template.json) and [tests](../tests/test_runtime.py).

## First run

Run the following commands from the repository directory. The example describes a **fictional** quotation process; it is not a report of real results.

```bash
python3 .claude/skills/toyota-way-advisor/scripts/advisor_runtime.py check .claude/skills/toyota-way-advisor/assets/late-quotes.case.json --gate recommendation
python3 .claude/skills/toyota-way-advisor/scripts/advisor_runtime.py record .claude/skills/toyota-way-advisor/assets/late-quotes.case.json --gate experiment --trace .advisor-data/events.jsonl
python3 .claude/skills/toyota-way-advisor/scripts/advisor_runtime.py verify-trace .advisor-data/events.jsonl
```

The first command checks the record without writing anything. The second repeats the check and appends its result to the local journal. The third checks the format and hash links in the existing journal. It does not establish the author's identity or the truth of measurements.

Print the installed version with `--version`. Start a new case of your own with:

```bash
python3 .claude/skills/toyota-way-advisor/scripts/advisor_runtime.py init .advisor-data/my-case.json
```

Complete the file with the advisor. An empty template intentionally fails the gates. If data is missing, record that gap and collect an observation or an honestly labelled user report; do not invent measurements to obtain a passing result. `init` does not overwrite an existing file.

## What a case record contains

| Field | Meaning |
|---|---|
| `schema_version`, `case_id` | Format version `1` and a case identifier. Use a technical identifier without personal data. |
| `title`, `mode`, `problem`, `goal` | Topic, mode (`diagnose` / `decide` / `review` / `improve`), problem description and desired outcome. |
| `evidence` | Materials with a unique `id`, a provenance description in `source`, a brief `summary`, a `date` and a `kind`. |
| `claims` | Claims with an `id`, `text`, an `observed` / `reported` / `hypothesis` status and a list of `evidence_ids`. |
| `decision` | A recommendation, at least one alternative, a brief rationale and limitations. |
| `experiment` | Trial description, owner, metric and unit, direction of change, baseline and its sources, target, review date and stop condition. |
| `outcome` | A numerical result or an inconclusive outcome, sources, summary and limitations on interpretation. |

The evidence `kind` can be `observed`, `reported`, `document` or `measurement`. An `observed` claim declares how the knowledge was obtained; it is not a certificate issued by the program. A user's statement that “quotes are usually late” can be recorded as `reported`, with “user report in this conversation” as its source. It does not automatically become a measurement of waiting time.

Additional fields are allowed, but the runtime does not validate them. Do not use them as a hidden security policy. The model can describe several hypotheses, but at least one claim labelled as an observation or report must reference existing evidence.

## Three executable checks

| Gate | What the code requires | What a passing result does not establish |
|---|---|---|
| `recommendation` | Problem and goal descriptions; valid evidence metadata; unique identifiers; at least one `observed` or `reported` claim with existing sources; sources for every claim with either status; a recommendation, alternative, rationale and limitations. | Whether a source exists outside the record, is reliable and current, or actually supports the claim; whether the advice is sound. |
| `experiment` | Everything above, plus a trial description, owner, metric, unit, `baseline_evidence_ids`, finite `baseline` and `target` values, an `increase` or `decrease` direction, a target consistent with that direction, a valid review date and a stop condition. | Authorization to act, the owner's permissions, measurement quality, actual risk or the target's feasibility. |
| `closure` | Everything above, plus an outcome summary and limitations. `target_met` or `target_not_met` requires a number, a source and consistency between the number and the specified threshold. `inconclusive` or `stopped` allows the case to close honestly without a number. | A causal link between the trial and the change; lasting improvement; absence of side effects. |

The checks are cumulative in their required fields, but each evaluates an **independent snapshot** of the record. This is not a state machine: running `closure` does not require a previous `experiment` event. Success is not mandatory—an inconclusive outcome is a valid conclusion.

Dates are checked as real calendar dates in `YYYY-MM-DD` format. The runtime does not assess whether a source is outdated or a deadline is still relevant. A hypothesis without evidence is allowed and remains a hypothesis. The existence of an evidence identifier does not mean that the program has checked its content.

The current experiment format supports one primary numerical metric and a direction of improvement. Balancing measures, side effects, sample comparability and stop conditions are described in text. The recommendation gate is sufficient for purely qualitative decisions; do not invent an artificial number just to pass the experiment gate.

## CLI results and integration

Results are returned as JSON. A check reports `allowed`, the rules version in `gate_version`, and a list of violations with a code, field path and correction hint. `record` adds `event_hash` only after the journal has been written and `fsync` has completed.

| Exit code | Meaning for the calling workflow |
|---|---|
| `0` | The command completed successfully; for `check` / `record`, the selected gate passed. |
| `2` | A successfully read record does not meet the gate. The CLI parser also uses this code for invalid arguments; distinguish the cases using JSON on stdout or the message on stderr. |
| `1` | An input, read, write or journal-integrity error. Do not treat a missing result as permission. |

The program calling the runtime must handle nonzero exit codes and check the exact version of the record it will use next. Changing the record after validation invalidates the previous result. Adding a command to the model's instructions does not create an enforced barrier around other tools. The repository contains no executor for purchases, messaging or changes to the user's systems; such integrations need their own permission and confirmation checks.

A gate blocks only the relevant stage. The advisor can still collect missing information, explain uncertainty or propose a measurement method.

## What the journal records

Each JSONL line contains the event and rules versions, a sequence number, UTC time, gate name, `case_id`, a digest of the entire case record, the result, violation codes, the previous event's hash and its own SHA-256 hash. Failed gate checks are recorded too. A parsing or write error can prevent an entry from being created—this file does not guarantee a record of every invocation.

In the case rationale, record concise decision factors, alternatives considered and limitations. **Do not record the model's internal chain of thought.** The journal contains the check result and a reference to the case record, not hidden thoughts or the complete conversation.

The digest links an entry to the exact content of the record. The journal **does not store previous versions of the record**. If a reproducible history of recommendation content is needed, retain the relevant JSON versions in a controlled archive; a digest alone cannot recover the text. The runtime is not a full distributed tracing system, an OpenTelemetry integration or an automatic recorder of every tool call.

## Integrity, concurrent writes and privacy

Before appending an entry, the runtime checks the existing chain. A file lock created atomically with `O_EXCL` permits one cooperating writer; a second receives an error and can retry after the first finishes. An interrupted process may leave a lock behind. Establish whether a write is still in progress before removing an orphaned lock. The runtime does not automatically remove it based on age.

A corrupted entry, a change in the middle of the history or an incomplete final line stops further writes. A read may fail during a concurrent write; retry after the writer finishes. A disk error can occur after a partial or complete write: inspect the file's state before retrying the operation. There is no automatic repair of corrupted history.

The hash chain detects many accidental or partial changes. **It does not protect against someone who can rewrite the entire file and recompute its hashes. It also cannot detect removal of a valid suffix of the history without an external checkpoint.** It does not establish the author's identity or a trusted timestamp. Stronger auditing requires a separate store or signed checkpoint outside the writer's control.

New data files receive `0600` permissions where the file system supports them. Existing permissions are not changed. The journal cannot be a symbolic link, and the case record and journal cannot be the same file, including through a hard link. These safeguards address common mistakes in a trusted local directory; they are not a sandbox against another process allowed to change directories or files.

The runtime sends no data anywhere. However, case records are ordinary, unencrypted JSON, and `case_id` appears in the journal. Use technical identifiers, retain only the evidence summaries needed, and keep case data out of the repository. The runtime does not automatically anonymize text or manage data-deletion deadlines.

## Implementation verification

```bash
python3 -m unittest discover -s tests -p 'test_runtime.py' -v
```

Tests cover source references and numerical data, inconsistent outcomes, invalid JSON, recommendations without required evidence references, refusal to overwrite files, actual CLI execution, journal integrity, writer conflicts and refusal to report success after a write error. One test deliberately demonstrates a safeguard's limit: removing a valid suffix of the history remains undetectable without an external checkpoint. The code is layered so that the gate rules stay free of file access; see the [code layout](../CONTRIBUTING.md#code-layout).
