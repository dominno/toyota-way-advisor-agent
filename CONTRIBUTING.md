# Contributing

Bug reports, documentation fixes, and focused improvements are welcome. Open an issue first for larger changes. Report security problems privately as described in the [security policy](SECURITY.md). Write all repository documentation in English.

## Layout

Everything the skill needs lives in [`.claude/skills/toyota-way-advisor/`](.claude/skills/toyota-way-advisor/README.md): `SKILL.md`, `references/`, `assets/`, `LICENSE`, `agents/openai.yaml` (Codex metadata) and `scripts/` (`advisor_runtime.py` and its `toyota_advisor/` package). Keep that directory tool-neutral and self-contained: its links stay inside it, and it contains no symbolic links.

The Claude Code subagent is a separate thin adapter in [`.claude/agents/toyota-way-advisor.md`](.claude/agents/toyota-way-advisor.md). It loads the shared skill instead of repeating its procedure. [`.claude-plugin/`](.claude-plugin/plugin.json) declares both components for plugin installation. `.agents/skills/toyota-way-advisor` is a relative symlink to the skill for Codex; do not replace it with a copy.

Files outside the skill directory (`README.md`, `docs/`, `evals/`, `tests/`, `.github/`) are for the repository only and must never be needed at runtime.

## Code layout

`scripts/advisor_runtime.py` is a thin entry point for the `scripts/toyota_advisor/` package, built as a small hexagonal architecture in four layers:

- **CORE** (`toyota_advisor/core/`) holds the domain rules: the case gates (`gates.py`), journal events and their verification (`trace.py`), blank case records (`records.py`), strict JSON and hashing (`jsonio.py`), and value predicates (`values.py`). It performs no I/O: no files, processes, clock, or randomness.
- **PORT** (`toyota_advisor/port/`) holds the storage interfaces `CaseStore` and `TraceStore` (`storage.py`) and the use cases that drive CORE through them (`usecases.py`: `check`, `record`, `verify`, `start_case`). It imports CORE only.
- **ADAPTERS** (`toyota_advisor/adapters/`) implement the ports for local files (`filesystem.py`): atomic case creation, a lock file per journal, and durable appends.
- **CLI** (`toyota_advisor/cli/`) holds the argument parser (`parser.py`) and the composition root (`main.py`) that wires adapters, the clock, and identifiers into the use cases. Nothing imports the CLI.

[`tests/test_architecture.py`](tests/test_architecture.py) checks the import direction, the absence of I/O in CORE, import cycles, a thin entry point, and module and function sizes. A new storage backend is a new adapter implementing the PORT interfaces; CORE and the use cases stay unchanged.

Prefer the simplest change that keeps these boundaries (KISS). Keep each rule in one place (DRY): gate rules live only in CORE, file handling only in the adapter.

## Checks

Runtime uses the Python standard library only, Python 3.10+. Run the full suite before every pull request:

```sh
python3 -m unittest discover -s tests -v
```

It covers the gates and journal, the repository and plugin structure, local links, the evaluation schema, SVG XML, the portable skill copy, and the architecture rules. For behavior changes to gates, tracing, or installation, add a regression test. Render modified SVGs and inspect the result.

Structural checks never prove evidence, causal effect, permission, or model quality. Keep synthetic fixtures clearly labelled, and keep personal case records, secrets, and live traces out of version control. Cite primary sources for factual claims, with their exact scope and limitations.
