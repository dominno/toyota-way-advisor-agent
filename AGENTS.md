# Repository work

Keep this a general advisory package. Software development is one possible context, not the default workflow. Preserve the independent, tool-neutral core under `.claude/skills/toyota-way-advisor/`: everything the skill needs lives in that one directory, and nothing outside it is read at runtime. Keep `.agents/skills/toyota-way-advisor` a relative symlink to it. See CONTRIBUTING.md for the layout.

Keep the Claude Code adapter in `.claude/agents/toyota-way-advisor.md` and plugin manifests in `.claude-plugin/`. The adapter must load the shared skill rather than duplicate its advisory procedure. Plugin installation includes the skill and subagent; skill-only installers do not install agent definitions. Keep plugin component paths contained in the repository, and preserve the distinction between Claude agents and Codex's `agents/openai.yaml` metadata.

Use concise imperative instructions in SKILL.md and load detailed references only when relevant. Keep human onboarding in README.md and docs/. Runtime uses Python standard library only, Python 3.10+.

Keep the runtime's hexagonal layers in `scripts/toyota_advisor/`: core (pure domain, no I/O) <- port (storage interfaces and use cases) <- adapters (filesystem) <- cli (composition root); `scripts/advisor_runtime.py` stays a thin entry point. Apply KISS, DRY, and SOLID: the simplest change that keeps the boundaries, each rule in one place, and new storage as a new adapter rather than branches in core.

Write all repository documentation in English, including examples, templates, evaluation descriptions, diagram labels, and accessibility text.

For behavior changes to gates, tracing, or installation, add a meaningful regression test and run `python3 -m unittest discover -s tests -v`. The suite includes repository structure and architecture checks; run it before publication. Render modified SVGs and inspect the result.

Never claim structural validation proves evidence, causal effect, permission, or model quality. Keep synthetic fixtures clearly labelled. Keep user case records, secrets, and live traces out of version control. Do not add autonomous executors, telemetry, or self-modification as incidental changes.

Cite primary sources for factual claims, with their exact scope and limitations. Do not describe unimplemented mechanisms as implemented. Reuse explicit user authorization; follow host permissions for external side effects.
