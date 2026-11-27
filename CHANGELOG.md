# Changelog

## 0.2.0 — 2026-11-27

First open-source release under the MIT license.

- Portable `toyota-way-advisor` skill with consultation, principles, and runtime references, a case template, and a fictional example case.
- Claude Code plugin with a separate read-and-research-only `toyota-way-advisor` subagent that loads the shared skill.
- Optional local runtime (`scripts/advisor_runtime.py`, Python 3.10+, standard library only): `init`, `check`, `record`, `verify-trace`, and `--version`, built as a layered `toyota_advisor` package (core, port, adapters, cli).
- `.agents/skills/toyota-way-advisor` symlink for Codex in this checkout.
- Installation through the skills CLI, the Claude plugin, or a manual copy of the skill directory.
- Ten model evaluation scenarios with pass and fail criteria.
