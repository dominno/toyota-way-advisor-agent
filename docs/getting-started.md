# Getting started with Toyota Way Advisor

## Choose a specific problem

Start with a situation that matters to you or your team. Describe three things: **what is happening, what result you want, and which constraints matter**.

Examples:

- “We often search for tools in the workshop. We want to reduce workstation setup time, but we have no room for more storage.”
- “Meetings take up much of my week. I need time for focused work while staying connected with the team.”
- “Customers are waiting for a response. We are considering new software, but we do not know where the delay occurs.”
- “We have two options for organizing deliveries. I want to compare their cost, reliability, and impact on people's workload.”

You do not need to know the cause or have all the data. Be explicit about what you do not know. Your account is a starting point; the advisor should distinguish it from observations it has independently checked.

## Install the skill in your assistant

From your project directory, run:

```bash
npx skills add dominno/toyota-way-advisor-agent
```

Select `toyota-way-advisor` and the assistant you use, such as Codex, Cursor, OpenCode, or Claude Code. The [installation guide](../README.md#install-the-portable-skill-with-npx-skills-add) covers prerequisites, explicit agent selection, and project or global scope. The skill uses your assistant's own model and tools.

## Start a conversation without configuring tools

In an environment that supports skills, load the `toyota-way-advisor` package. In a general assistant, provide the [agent instructions](../.claude/skills/toyota-way-advisor/SKILL.md) and the supporting materials they reference. If the assistant cannot read files, supply the relevant content in the conversation.

Example prompt:

> Use Toyota Way Advisor. Help me analyze this situation: [description]. I want [goal], within these constraints: [time, cost, quality, available people]. Separate what is known from assumptions. Suggest one practical next step and a way to check its result.

The advisor can prepare a useful observation plan even without access to documents, the internet, or a terminal. It should make that limitation clear and avoid presenting proposed measurements as completed work.

## Optional: delegate a consultation in Claude Code

The [Claude Code plugin](claude-code.md) adds two ways to use the same advisory procedure:

- Use `/toyota-way:toyota-way-advisor` to apply the skill in your current conversation.
- Ask Claude to use the `toyota-way:toyota-way-advisor` subagent when you want a separate consultation that returns findings to the main session.

For delegation, pass the problem, goal, constraints, available evidence or file paths, and the user's local date if a calendar deadline matters. Do not assume the subagent has the main conversation's full history. A useful request is:

> Use the toyota-way:toyota-way-advisor subagent. Our team has too many meetings. We want more focused work time while preserving necessary coordination. We have no measurements yet. Give us the smallest useful observation step and the main uncertainty.

The subagent can read files and research sources. It returns advice to the parent session, which can discuss it with you, save a case record, or run an optional gate using its own available tools and permissions.

## Example: delayed quotes

The following scenario is **fictional**. It illustrates the approach.

**Situation.** Customers of a small company wait several days for a quote. Someone suggests buying a CRM system.

**Goal.** Reduce the time from an inquiry to a sent quote while maintaining pricing accuracy and a reasonable team workload.

**The advisor's first step.** Establish how a quote actually moves through the company. For several recent inquiries, record when each arrived, whether the information was complete, handoffs between people, time spent waiting for decisions, and when the quote was sent. The sample should include both typical and more difficult cases.

**Possible hypotheses.** Customer information is missing; approvals wait for one person; the team starts too many quotes at once. Each requires a separate check. A delay alone does not establish which explanation is correct.

**An example experiment after gathering data.** If observations point to missing information, use a short checklist of the information needed for one type of quote for a week. Measure response time, corrections, and overtime. Identify the experiment owner, review date, and stop conditions.

**Review.** Compare cases that are as similar as possible. A reduction in response time in a small sample may be promising, but does not by itself establish the cause. Consider changes in inquiry volume and difficulty, staff availability, and side effects.

The outcome may be to adopt the change, revise the experiment, gather more observations, or stop. A well-documented lack of improvement also helps inform the next decision.

## When to keep a case record

A JSON case record is useful when a consultation spans several sessions, you want to revisit assumptions, or you need a consistent outcome review. For a short piece of advice, the conversation may be enough.

From the project where the skill is installed, create a new record. The commands below use the Claude Code path; for Codex and other hosts that use `.agents/skills/`, adjust the prefix. Replace `/path/to/private-cases` with a persistent, private directory of your choice:

```bash
python3 .claude/skills/toyota-way-advisor/scripts/advisor_runtime.py init /path/to/private-cases/my-case.json
```

The command creates an empty template with a new identifier. It refuses to overwrite an existing file. Ask the main assistant to fill in the record from your conversation and the subagent’s findings, or edit it yourself. Keep your own cases in a private location outside the package's source files.

The main sections of the record:

| Section | What to record |
| --- | --- |
| Problem and goal | The specific situation, desired change, and selected mode of work. |
| Evidence | Where information came from, when it was obtained, and what kind of information it is. |
| Claims | Observed facts, reported information, or hypotheses, with evidence references where required. |
| Decision | The recommendation, alternatives, a brief rationale, and limitations. |
| Experiment | Scope, owner, metric, baseline, target, review date, and stop rule. |
| Outcome | The result, measurement sources, conclusions, and limitations of the comparison. |

See the [runtime documentation](runtime.md) for exact field requirements. An empty record intentionally fails the recommendation gate; fill in missing information rather than inventing data.

## Check the record before the next step

```bash
python3 .claude/skills/toyota-way-advisor/scripts/advisor_runtime.py check /path/to/private-cases/my-case.json --gate recommendation
```

The command returns JSON with the result and a list of violations. Each violation identifies the affected field. Passing the gate means the record meets its structural rules; a model or person still needs to assess its meaning, source quality, and the suitability of the decision.

To keep the validation result:

```bash
python3 .claude/skills/toyota-way-advisor/scripts/advisor_runtime.py record /path/to/private-cases/my-case.json --gate recommendation --trace /path/to/private-cases/my-case.trace.jsonl
```

Use the same history file for later reviews. `record` saves both passing and failing gate results. It does not add the complete case content to the history. Keep relevant versions of the case separately if you need to reconstruct what a particular digest referred to.

## Install it in your workflow

Use [npx skills add](../README.md#install-the-portable-skill-with-npx-skills-add) to install the portable skill for your chosen assistant. Copying the skill directory manually is another option. For Claude Code, the optional [plugin installation](claude-code.md#install-the-complete-plugin) adds the skill and the subagent together.

The skill package is self-contained: `.claude/skills/toyota-way-advisor/` contains its instructions, supporting materials, template, and script. The Claude-specific wrapper lives separately in `.claude/agents/toyota-way-advisor.md` and reads the same instructions. Copying that agent file alone does not copy the skill it needs.

If you connect the advisor to an external system, pass it a bounded consultation and receive a recommendation with evidence and uncertainty. The calling system handles records and any action, establishes authorization, and checks the gate result for the correct version of the case. Instructions alone do not create such a block.

## How to assess the first responses

Check whether the answer fits your situation, identifies sources and assumptions, considers alternatives, and ends with a feasible next step. If the advisor settles on one cause too quickly, ask: **“What observations could disprove this hypothesis?”** If the experiment seems too large, ask: **“What smaller scope would still teach us something useful?”**

Collecting these observations can guide improvements to the package based on real conversations. The [evaluation scenarios](../evals/README.md) show how to assess model behavior.
