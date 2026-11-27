# Toyota Way Advisor Agent

**An advisor that helps you understand a problem, choose a practical next step, and check whether the change helped.**

Use it when a problem keeps returning, a team is overloaded, a process takes too long, or you need to choose between possible solutions. It separates observations, reports, and hypotheses. It helps you follow how work actually happens, consider alternatives, and plan a small experiment with a measurable result.

This is a **general-purpose advisor** for personal, team, and organizational problems. You can use it for customer service, workshop organization, work planning, or decisions about how to proceed. Use it on its own or as part of your preferred workflow.

The repository contains a portable **Agent Skill** with an example case and an optional local Python validator. Install the skill with `npx skills add` for Codex, Cursor, OpenCode, Claude Code, or another [supported assistant](https://github.com/vercel-labs/skills/blob/main/docs/agents.md). An optional Claude Code plugin also provides a dedicated subagent. Your assistant supplies the language model and available tools.

## Where the ideas come from

The advisor is inspired by **Jeffrey K. Liker's [The Toyota Way: 14 Management Principles from the World's Greatest Manufacturer](https://www.oreilly.com/library/view/the-toyota-way/9780071392310/title.html)**, published by McGraw Hill. The book describes Toyota's management approach through fourteen principles. We adapt selected ideas to personal, team, and organizational problems.

| Foundation | Our adaptation in the advisor |
| --- | --- |
| Direct observation (*genchi genbutsu*) | Examine a specific situation and its evidence before explaining the problem. |
| Respect for people and attention to the system | Investigate workload, information, incentives, and constraints without inventing motives or blame. |
| Flow and quality | Look for waiting, oversized batches, and hidden problems; preserve useful safeguards. |
| Technology serving the work | Understand and improve the process before recommending automation or another tool. |
| Reflection and continuous improvement (*hansei*, *kaizen*) | Try a bounded change, compare the result with a prediction, and update the approach. |

The project began with short learning cards shared by its owner. Their historical anecdotes were not independently verified. The skill's [principles reference](.claude/skills/toyota-way-advisor/references/principles.md) lists the Toyota sources it relies on.

The agent instructions, validation gates, and tracing are engineering additions developed for this project. This is an independent adaptation, not an official Toyota or Jeffrey K. Liker product or a complete implementation of all fourteen principles.

## What you get

| When you bring… | The advisor helps you prepare… |
| --- | --- |
| “This problem keeps coming back.” | A problem statement, available evidence, possible causes, and a way to test them. |
| “The team cannot keep up.” | A picture of queues, handoffs, workload, and rules that may make work harder. |
| “Which solution should we choose?” | A comparison of options, decision criteria, costs, and assumptions to verify. |
| “Let's buy a tool to fix this.” | An understanding of the process change you need and what is worth automating. |
| “We made a change. Is it working?” | A comparison of the result with the target, measurement limitations, and a decision about the next step. |

A typical consultation produces: **what we know → what we do not know → what to do next → how to check the result**. A simple question may need only a short answer; a full case record is useful when it supports a decision or a later review.

## How it works

![Six consultation steps: define the goal, observe reality, investigate causes, compare options, plan a small experiment, and review the result before gathering new observations.](docs/images/advisor-workflow.svg)

1. **Define the problem and goal.** What should change, for whom, and within which constraints?
2. **Observe reality.** Use available observations, documents, and measurements. When information is missing, name the gap and propose how to gather it.
3. **Investigate possible causes.** Separate facts from hypotheses. Ask “why?” while the answers remain useful and supported; five is not a required count.
4. **Compare options.** Include leaving the situation unchanged. Check which trade-offs are real and which arise from assumptions.
5. **Propose a small experiment.** Define its scope, owner, metric, baseline, target, review date, and stop rule.
6. **Review the result.** Distinguish a met target, no improvement, an inconclusive result, and a stopped experiment. Use that result to decide whether to retain or change the approach.

Looking for systemic causes does not imply a predetermined answer. The advisor should not invent company policies, employee motives, or a single “root cause” when the evidence does not support them. Time reserves, inventory, and quality checks can also serve legitimate purposes; changing them requires understanding the risks.

## Your first conversation

After loading the skill, you can write:

> Help me analyze a problem using Toyota Way principles. At our small company, customers wait too long for a quote. I want to reduce response time without increasing errors or overtime. We do not have measurements yet. Suggest a practical first step.

A good answer should identify the information needed and suggest a limited next step, such as following a few recent inquiries from receipt to a sent quote. The cause of the delays remains a hypothesis to investigate.

See [.claude/skills/toyota-way-advisor/assets/late-quotes.case.json](.claude/skills/toyota-way-advisor/assets/late-quotes.case.json) for an example case record. **The data in this example is fictional.** It does not describe a completed deployment or demonstrate the advisor's effectiveness.

## Installation

### Install the portable skill with `npx skills add`

Run this in the project where you want to use the advisor:

```bash
npx skills add dominno/toyota-way-advisor-agent
```

Select `toyota-way-advisor` and your assistant in the installer. The [skills CLI](https://github.com/vercel-labs/skills) requires Node.js 22.20 or later with npm/npx and Git.

To select an assistant explicitly, use its `-a` flag:

| Assistant | Flag |
| --- | --- |
| Codex | `-a codex` |
| Cursor | `-a cursor` |
| OpenCode | `-a opencode` |
| Claude Code | `-a claude-code` |

For example, install for Codex:

```bash
npx skills add dominno/toyota-way-advisor-agent --skill toyota-way-advisor -a codex
```

Replace `-a codex` with another flag from the table, or combine flags to select several assistants. Installation is scoped to the current project; add `-g` to make the skill available across your projects. See the [installation reference](https://github.com/vercel-labs/skills/blob/main/docs/commands.md#skills-add) for authentication and other options.

The installed package includes the advisory instructions, supporting references, templates, MIT license, and optional Python runtime. It uses your assistant's model and tools. Claude Code is not required, and its separate subagent is only added by the optional plugin below.

To inspect available skills before installing, or list skills in your current project:

```bash
npx skills add dominno/toyota-way-advisor-agent --list
npx skills list
```

After installation, ask your assistant to use **Toyota Way Advisor** and describe your problem. Use the [first-conversation example](#your-first-conversation) to get started.

### Optional: Claude Code skill and subagent plugin

Use this route when you want a dedicated Claude Code subagent as well as the skill. Run these commands in your terminal:

```bash
claude plugin marketplace add dominno/toyota-way-advisor-agent
claude plugin install toyota-way@toyota-way-advisor-agent --scope user
```

User scope makes the plugin available across your projects on this machine. For a shared project configuration, run the second command from that project with `--scope project` instead. See the [Claude Code installation guide](docs/claude-code.md) for scope selection, verification, updates, and removal.

![The Claude plugin installs a shared skill and a dedicated subagent. The main Claude session delegates a problem, the subagent reads the skill and investigates evidence, then returns advice. The main session handles records and optional validation.](docs/images/claude-installation.svg)

**Use the skill in your current conversation:**

```text
/toyota-way:toyota-way-advisor Help me reduce delays in replying to customers without increasing errors or overtime.
```

**Delegate a consultation to the subagent:**

```text
Use the toyota-way:toyota-way-advisor subagent to examine this problem: customers wait too long for quotes. We have no measurements yet. Return the evidence gaps, plausible explanations, and one small next step.
```

You can also type `@` and select `toyota-way:toyota-way-advisor` from the agent picker, or manually type `@agent-toyota-way:toyota-way-advisor`. The subagent defaults to **Fable**, reads the shared skill instructions, works in a separate context, and returns its findings to the calling session. Its tools allow reading files and researching sources; the parent session handles case-file writes, optional Python checks, and authorized actions. The [official subagent documentation](https://code.claude.com/docs/en/sub-agents) describes delegation and invocation.

Choose one installation route per host and scope to avoid loading two copies of the skill. If you already installed the standalone skill and want the subagent, use the migration steps in the [Claude Code guide](docs/claude-code.md#switch-from-a-skill-only-installation).

### Manual copy or another environment

Without Node.js, copy the whole skill directory:

```bash
git clone https://github.com/dominno/toyota-way-advisor-agent.git
cp -R toyota-way-advisor-agent/.claude/skills/toyota-way-advisor /path/to/project/.agents/skills/
```

Replace `/path/to/project` with the correct path and choose the [skill directory used by your assistant](https://github.com/vercel-labs/skills/blob/main/docs/agents.md). Copy the directory as a whole and check that the destination does not already hold a customized copy. A manual copy does not install the Claude subagent.

For another environment, use [SKILL.md](.claude/skills/toyota-way-advisor/SKILL.md) as the advisor's instructions and provide its referenced materials. Copy the entire `.claude/skills/toyota-way-advisor/` directory when installing a package. The conversation itself requires no Python, database, API setup, or telemetry configuration. See [getting started](docs/getting-started.md) for an example consultation.

### Repository layout

| Path | Purpose |
| --- | --- |
| `.claude-plugin/plugin.json` | Declares the `toyota-way` plugin and its skill and agent paths. |
| `.claude-plugin/marketplace.json` | Makes this GitHub repository a plugin installation source. |
| `.claude/skills/toyota-way-advisor/` | The whole skill: instructions, references, templates, the example case, and the optional runtime. Nothing outside it is needed at runtime. |
| `.agents/skills/toyota-way-advisor` | Relative symlink to the skill for Codex in this checkout; not a copy. |
| `.claude/agents/toyota-way-advisor.md` | Claude Code subagent definition and handoff instructions. |
| `.claude/skills/toyota-way-advisor/agents/openai.yaml` | Codex skill UI metadata; it does not define a Claude subagent. |
| `docs/`, `evals/`, `tests/` | Human guides and diagrams, model evaluation scenarios, and executable checks. Repository-only. |

## Gates and validation history

![Three layers: advisor instructions, optional local gates with JSONL history, and the host environment that supplies the model, tools, and permissions.](docs/images/advisor-boundaries.svg)

The optional `advisor_runtime.py` module requires **Python 3.10 or later** and uses only the standard library. It checks a case record in JSON using three gates:

| Gate | Purpose |
| --- | --- |
| `recommendation` | Checks that the problem, claims, and recommendation are complete and that evidence references are valid. |
| `experiment` | Also checks the experiment plan: metric, baseline and its sources, target, review date, owner, and stop rule. |
| `closure` | Checks the recorded outcome and whether a claimed target achievement agrees with the supplied numbers. |

You can run the gates independently. **They validate the structure and consistency of a record.** They do not establish whether a source is truthful, a recommendation is sound, or someone has authorized an action. They also do not enforce a sequence of stages.

Check the fictional example:

```bash
python3 .claude/skills/toyota-way-advisor/scripts/advisor_runtime.py check .claude/skills/toyota-way-advisor/assets/late-quotes.case.json --gate experiment
```

Record the validation result and verify the history:

```bash
python3 .claude/skills/toyota-way-advisor/scripts/advisor_runtime.py record .claude/skills/toyota-way-advisor/assets/late-quotes.case.json --gate experiment --trace /tmp/toyota-advisor-demo.jsonl
python3 .claude/skills/toyota-way-advisor/scripts/advisor_runtime.py verify-trace /tmp/toyota-advisor-demo.jsonl
```

The JSONL history contains validation metadata, the result, violation codes, and a digest of the checked case. Events are linked by hashes. This can detect some corruption or changes, but anyone able to rewrite the entire file can also rebuild a valid chain. Without an external checkpoint, it also cannot detect removal of a valid suffix of the history. It is not a signed, tamper-proof audit or full tracing of every tool call. The history does not record the model's hidden reasoning.

For a correctly invoked check, exit code `0` means the gate passed, `2` means violations were found, and `1` means a read or execution error. Invalid command arguments can also produce code `2`; the error description distinguishes these cases. To make a gate block an operation in another system, the integration must check its result before acting. See the [runtime documentation](docs/runtime.md) for integration rules and the data format.

## What is included and what needs integration

| Component | Status |
| --- | --- |
| Advisor instructions and supporting materials | Included; usable with a compatible assistant. |
| Claude Code subagent and plugin manifests | Included; plugin installation makes both the skill and subagent available. |
| Local case validator, gates, and validation history | Included; explicitly invoked by the user or host environment. |
| Language model, web browsing, and document access | Supplied by the environment running the advisor. |
| Executing decisions, permissions, and confirmations | The user's and integration's responsibility; the package does not perform business actions itself. |
| Full tool tracing, authenticated audit, and persistent memory across sessions | Not supplied. |
| Evidence that the advisor improves decision quality | Requires a separate study; package tests do not establish this. |

## How we check quality

Local tests cover the runtime, the repository structure, and the plugin packaging. Model behavior is assessed separately with evaluation scenarios. A working parser or valid SVG file does not establish the quality of the advice.

```bash
python3 -m unittest discover -s tests -v
```

The suite also checks the runtime's [layered architecture](CONTRIBUTING.md#code-layout). See [evaluation scenarios](evals/README.md) for how to assess model behavior and the limits of the trials so far.

## License

This project's original code, agent instructions, examples, and documentation are licensed under the **[MIT License](LICENSE)**. Copyright (c) 2026 Dominik Szopa.

In practical terms:

- You may use, copy, modify, merge, distribute, sublicense, and sell the software, including for commercial purposes.
- You must retain the copyright notice and MIT permission notice in copies or substantial portions of the software.
- The MIT License does not require you to publish your modifications or their source code.
- The software is provided **"AS IS"**, without warranties, with the limitation of liability stated in the full license.

The license covers only rights the project's copyright holders can grant. It does not relicense third-party books, excerpts, illustrations, logos, or trademarks. References and attribution do not place those materials under MIT or imply endorsement by Toyota, Jeffrey K. Liker, or McGraw Hill.

See [LICENSE](LICENSE) for the governing terms and the [Open Source Initiative's MIT License page](https://opensource.org/license/mit) for the standard license text.

## Further documentation

- [Claude Code installation and subagent use](docs/claude-code.md)
- [Getting started and an example consultation](docs/getting-started.md)
- [Gates, data format, and local history](docs/runtime.md)
- [Shared skill instructions](.claude/skills/toyota-way-advisor/SKILL.md)
- [Claude Code subagent definition](.claude/agents/toyota-way-advisor.md)
- [Contributing and code layout](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Changelog](CHANGELOG.md)
