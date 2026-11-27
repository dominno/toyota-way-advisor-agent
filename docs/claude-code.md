# Claude Code installation and subagent use

Install the **plugin** when you want both the Toyota Way skill and a dedicated Claude Code subagent. Install only the **skill** when you want its instructions in your current conversation or in another compatible host.

The advisory procedure lives in one portable skill folder. For Codex, Cursor, OpenCode, and other supported assistants, start with the [portable installation instructions](../README.md#install-the-portable-skill-with-npx-skills-add). The plugin described here adds the Claude-specific subagent.

## Choose the installation route

| Route | What becomes available | Invocation in Claude Code |
| --- | --- | --- |
| Claude plugin | Skill and separate subagent | `/toyota-way:toyota-way-advisor` or `@agent-toyota-way:toyota-way-advisor` |
| `npx skills add` | Skill only, for the selected hosts | `/toyota-way-advisor` |
| Manual copy | Skill only, at the chosen destination | `/toyota-way-advisor` when copied to a Claude skills directory |
| Source checkout | Project skill and project agent while working in this repository | Unqualified local names; useful for development |

Use one route per host and scope. Installing the same skill independently and through the plugin can expose both qualified and unqualified copies. Their instructions can diverge after an update.

## Install the complete plugin

Use a current Claude Code installation and Git. The repository `dominno/toyota-way-advisor-agent` is public; check your network and Git configuration if the clone fails. Do not place tokens in instructions, manifests, or commands saved in this repository.

Run in your terminal:

```bash
claude plugin marketplace add dominno/toyota-way-advisor-agent
claude plugin install toyota-way@toyota-way-advisor-agent --scope user
```

The identifiers are deliberately distinct:

| Identifier | Value |
| --- | --- |
| GitHub repository | `dominno/toyota-way-advisor-agent` |
| Marketplace | `toyota-way-advisor-agent` |
| Plugin | `toyota-way` |
| Skill | `toyota-way-advisor` |
| Subagent | `toyota-way-advisor` |

For a project configuration, run the install command from the destination project with `--scope project`. For your use in that repository only, choose `--scope local`. User scope applies across your projects on the same machine. A shared project setting does not download the plugin for collaborators; they also install it themselves. See the [official installation documentation](https://code.claude.com/docs/en/plugins/install).

Inside an interactive Claude Code session, the corresponding entry points are:

```text
/plugin marketplace add dominno/toyota-way-advisor-agent
/plugin install toyota-way@toyota-way-advisor-agent
```

The second command opens the plugin details panel. Review it and select the installation scope. Read the resulting status and use `/reload-plugins` if Claude reports pending changes.

## Verify both components

In your terminal, `claude plugin list` should show `toyota-way@toyota-way-advisor-agent` as enabled at the intended scope. In an interactive session:

1. Type `/` and find `/toyota-way:toyota-way-advisor`.
2. Type `@` and select `toyota-way:toyota-way-advisor` from the agent picker. Alternatively, manually type `@agent-toyota-way:toyota-way-advisor`; the manual form resolves when submitted even if the typeahead shows file matches.
3. Delegate a bounded consultation, for example:

   > Use the toyota-way:toyota-way-advisor subagent. I have 45 minutes, an invoice due today, two non-urgent emails, and a cupboard to organize. Help me choose the next action.

4. Inspect the subagent's transcript. It should read the bundled `SKILL.md` before advising and return a result to the main session. Check the actual file read, rather than relying on a statement that the skill was loaded.

This checks discovery, loading, and delegation on your host. A skill appearing in the slash menu does not establish that the separate subagent works. Running `claude --agent ...` makes that agent the main session; it is not a parent-to-subagent delegation test. See [explicit subagent invocation](https://code.claude.com/docs/en/sub-agents#invoke-subagents-explicitly).

## What the subagent does

The [agent definition](../.claude/agents/toyota-way-advisor.md) is a thin Claude-specific wrapper. It identifies when to delegate, uses `model: fable`, and permits `Read`, `Glob`, `Grep`, `WebFetch`, and `WebSearch`. Fable is the configured default; an explicit per-invocation model selection can take precedence under [Claude Code's model-selection rules](https://code.claude.com/docs/en/sub-agents#choose-a-model). Available capabilities still depend on the host and its permissions. It has no shell, file-write, or nested-agent tool in its allowlist.

At startup, the wrapper instructs the subagent to read the shared [skill instructions](../.claude/skills/toyota-way-advisor/SKILL.md) and load references only as needed. In a plugin, its path is resolved from `${CLAUDE_PLUGIN_ROOT}`. Current Claude Code substitutes that variable in agent Markdown; it is not an environment variable automatically supplied to arbitrary shell commands. The [manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference#environment-variables) documents this behavior. Inspect the transcript to verify that a particular run followed the loading instruction.

When Claude loads the agent directly from this repository's `.claude/agents/` directory, the wrapper instead uses the adjacent project skill. That fallback is for a complete source checkout. Copying the agent Markdown file by itself into another project or into `~/.claude/agents/` does not install its dependencies; use the plugin for reuse across projects.

The parent should pass the problem, desired outcome, constraints, relevant source paths, known observations, and the user's local date when dates matter. The subagent returns a recommendation, evidence and its limits, alternatives or hypotheses, and a practical next check. It can also identify information needed for a case record.

The **parent session** discusses the result with the user, writes any requested case record, and runs optional [runtime gates](runtime.md). Any real-world action remains with the calling workflow and its authorization. The subagent does not claim that an unexecuted gate passed or that a proposed experiment happened.

The skill's `agents/openai.yaml` is separate Codex UI metadata. The Claude subagent is `.claude/agents/toyota-way-advisor.md`.

## Install only the skill

Use `npx skills add` for a standalone skill installation:

```bash
npx skills add dominno/toyota-way-advisor-agent --skill toyota-way-advisor -a claude-code
```

Use `-a codex`, `-a cursor`, or `-a opencode` for those assistants; combine flags when needed. Add `-g` for a global installation. This copies or links the complete skill folder, including its references, MIT license, and Python runtime, but does not install the separate Claude agent definition. See the [skills CLI project](https://github.com/vercel-labs/skills) for current prerequisites, supported hosts, and removal options.

Without Node.js, copy the whole skill directory yourself:

```bash
git clone https://github.com/dominno/toyota-way-advisor-agent.git
cp -R toyota-way-advisor-agent/.claude/skills/toyota-way-advisor /path/to/project/.claude/skills/
```

Copy the directory as a whole; the runtime finds its template and package relative to its own location. Check first that the destination does not already hold a customized copy. A manual copy installs only the skill; it does not edit Claude settings or install the plugin.

## Switch from a skill-only installation

First preserve any local modifications to the standalone skill. If it was installed with the `skills` CLI, use `npx skills remove` to select this skill for the relevant host and scope. If it was copied manually, move that exact installed skill directory out of the host's skills directory. Keep personal case records separately.

Then install the complete plugin and verify both qualified names. Keep a standalone Codex installation if you still use Codex; the duplication to avoid is two copies in the same host and scope. Migrate useful local changes deliberately instead of modifying a plugin cache, which can be replaced by updates.

## Update or remove the plugin

For the user-scoped installation above:

```bash
claude plugin marketplace update toyota-way-advisor-agent
claude plugin update toyota-way@toyota-way-advisor-agent --scope user
```

Use the scope you originally selected. Apply pending changes with `/reload-plugins` in a running session, then check the skill and subagent again.

To uninstall that plugin:

```bash
claude plugin uninstall toyota-way@toyota-way-advisor-agent --scope user
```

Uninstalling the plugin is separate from managing case files stored in a private directory of your choice. Keep or delete those records deliberately. The [plugin command reference](https://code.claude.com/docs/en/plugins/cli-reference) documents scope and lifecycle commands.

## Develop and validate a local copy

The manifests explicitly point to `.claude/skills/toyota-way-advisor/` and `.claude/agents/toyota-way-advisor.md`. Agent entries name Markdown files; skill entries name directories. The [plugin manifest](../.claude-plugin/plugin.json) owns these paths, while the [marketplace manifest](../.claude-plugin/marketplace.json) points to the repository root.

Run the repository checks from the checkout:

```bash
python3 -m unittest discover -s tests -v
```

The suite includes the repository structure checks and the [architecture rules](../CONTRIBUTING.md#code-layout).

Where the Claude CLI is installed, also validate both manifests:

```bash
claude plugin validate .claude-plugin/plugin.json --strict
claude plugin validate .claude-plugin/marketplace.json --strict
```

On Claude Code 2.1.289 or later, `claude plugin validate . --strict` checks co-located manifests and components together. This version condition and the validation limits are documented in the [native validator reference](https://code.claude.com/docs/en/plugins/cli-reference#plugin-validate).

For a local integration test, start Claude from a separate test project:

```bash
claude --plugin-dir /absolute/path/to/toyota-way-advisor-agent
```

This loads the plugin for that session. Follow the discovery and delegation checks above. A separate working directory avoids confusing the checkout's unqualified project agent with the plugin agent under test.

Repository tests establish package structure and local runtime behavior. Native manifest validation checks Claude's packaging contract and declared component discovery. An authenticated Claude Code consultation is a further check of actual loading and delegation; neither a file-presence assertion nor a Python test substitutes for it. No live Claude Code delegation result is currently recorded in this repository; the [evaluation scenarios](../evals/README.md) cover model behavior separately.

The packaging check on November 27, 2026 used Claude Code **2.1.332**. Both manifest checks and the combined directory check passed with `--strict`; Claude reported the skill and agent as `toyota-way:toyota-way-advisor`. A local marketplace was registered and the plugin, then at version `0.1.0`, installed successfully in an isolated configuration directory. For version `0.2.0`, both manifest checks were repeated with `--strict` and passed; the isolated installation was not repeated. These were local packaging tests, not a GitHub retrieval test or a model conversation.
