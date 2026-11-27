# toyota-way-advisor

[Skill instructions](SKILL.md) · [Runtime](references/runtime.md) · [Assets](assets/README.md)

This directory is the whole skill. Installers copy it as is; nothing outside it is read at runtime. It is tool-neutral: the Claude Code subagent lives separately in the repository's `.claude/agents/` and loads this skill, while `agents/openai.yaml` is Codex interface metadata, not an agent definition.

| Path | Contents |
| --- | --- |
| [SKILL.md](SKILL.md) | The advisory procedure the assistant follows. |
| [references/](references/consultation.md) | Detailed consultation workflow, principles, and runtime commands, loaded only when relevant. |
| [assets/](assets/README.md) | The case template, optional case notes, and a fictional example case. |
| `scripts/advisor_runtime.py` | Optional local gates and journal (Python 3.10+, standard library only); a thin entry point for the `toyota_advisor` package. |

Run the optional runtime from the project where the skill is installed, for example:

```sh
python3 .claude/skills/toyota-way-advisor/scripts/advisor_runtime.py --version
python3 .claude/skills/toyota-way-advisor/scripts/advisor_runtime.py check .claude/skills/toyota-way-advisor/assets/late-quotes.case.json --gate experiment
```

Released under the [MIT license](LICENSE).
