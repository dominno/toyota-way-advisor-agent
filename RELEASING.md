# Releasing

1. Pick the version and set it in `VERSION` in [`toyota_advisor/__init__.py`](.claude/skills/toyota-way-advisor/scripts/toyota_advisor/__init__.py) and in [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json).
2. Rename the changelog's **Unreleased** heading to `## X.Y.Z — YYYY-MM-DD`. `tests/test_skill_layout.py` checks that all three agree.
3. Run `python3 -m unittest discover -s tests -v`.
4. Where the Claude CLI is installed, run `claude plugin validate .claude-plugin/plugin.json --strict` and `claude plugin validate .claude-plugin/marketplace.json --strict`.
5. Install from a local clone into a scratch project with `npx skills add <clone> --skill toyota-way-advisor -a claude-code -a codex -y`, then run the installed `scripts/advisor_runtime.py --version` and `init` on a scratch case.
6. Before changing repository visibility, review Git history, release artifacts, and GitHub Actions logs for private metadata and sensitive content.
