"""Repository structure checks used by the tests; they do not evaluate model behavior or prove evidence."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit


SKILL_NAME = "toyota-way-advisor"
SKILL_PATH = Path(".claude/skills") / SKILL_NAME
AGENT_PATH = Path(".claude/agents") / f"{SKILL_NAME}.md"
PLUGIN_NAME = "toyota-way"
MARKETPLACE_NAME = "toyota-way-advisor-agent"
ADVISORY_TOOLS = {"Read", "Glob", "Grep", "WebFetch", "WebSearch"}
MODES = {"diagnose", "decide", "review", "improve"}
REQUIRED_CASE_FIELDS = {
    "id", "mode", "prompt", "context", "pass_criteria", "fail_criteria"
}
LINK = re.compile(r"!?\[[^\]]*\]\(([^\s)]+)(?:\s+\"[^\"]*\")?\)")


def read_frontmatter(text: str, label: str) -> tuple[dict[str, str], str, list[str]]:
    """Read this repo's unquoted single-line scalar subset, not arbitrary YAML."""
    match = re.match(r"\A---\n(.*?)\n---\n", text, flags=re.S)
    if not match:
        return {}, text, [f"{label}: missing YAML frontmatter delimiters."]
    fields: dict[str, str] = {}
    errors = []
    for line in match.group(1).splitlines():
        key, separator, value = line.partition(":")
        value = value.strip()
        if not separator or not re.fullmatch(r"[a-z][A-Za-z]*", key) or key in fields:
            errors.append(f"{label}: invalid or duplicate frontmatter field.")
            continue
        # Reject YAML constructs this small validator cannot interpret. Native
        # Claude validation remains the authoritative host-specific check.
        if (not value or value[0] in "|>&*!{[\"'#@`" or ": " in value
                or " #" in value or value in {"true", "false", "null", "~"}):
            errors.append(f"{label}: {key} must be an unquoted single-line scalar.")
            continue
        fields[key] = value
    return fields, text[match.end():], errors


def read_manifest(path: Path, errors: list[str]) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise ValueError("expected a JSON object")
        return value
    except (OSError, ValueError) as error:
        errors.append(f"Cannot read {path.name}: {error}")
        return {}


def validate_plugin(root: Path) -> list[str]:
    """Check this repository's packaging contract, not Claude's full schema."""
    root = root.resolve()
    errors: list[str] = []
    plugin = read_manifest(root / ".claude-plugin/plugin.json", errors)
    marketplace = read_manifest(root / ".claude-plugin/marketplace.json", errors)
    if plugin.get("name") != PLUGIN_NAME:
        errors.append(f"plugin.json: expected plugin name {PLUGIN_NAME}.")
    version = plugin.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?", version):
        errors.append("plugin.json: version must have a semantic version format.")
    if not isinstance(plugin.get("description"), str) or not plugin["description"].strip():
        errors.append("plugin.json: description is required.")
    author = plugin.get("author")
    if not isinstance(author, dict) or not isinstance(author.get("name"), str) or not author["name"].strip():
        errors.append("plugin.json: author.name is required.")

    for key, expected in (("skills", SKILL_PATH), ("agents", AGENT_PATH)):
        entries = plugin.get(key)
        if entries != [f"./{expected.as_posix()}"]:
            errors.append(f"plugin.json: {key} must declare ./{expected.as_posix()} exactly once.")
        if not isinstance(entries, list):
            continue
        for raw in entries:
            if not isinstance(raw, str) or not raw.startswith("./"):
                errors.append(f"plugin.json: {key} paths must start with ./.")
                continue
            target = (root / raw).resolve()
            if not target.is_relative_to(root):
                errors.append(f"plugin.json: {key} path escapes the plugin root: {raw}")
            elif key == "skills" and not (target.is_dir() and (target / "SKILL.md").is_file()):
                errors.append(f"plugin.json: missing skill directory or SKILL.md: {raw}")
            elif key == "agents" and not (target.is_file() and target.suffix == ".md"):
                errors.append(f"plugin.json: missing agent Markdown file: {raw}")

    if marketplace.get("name") != MARKETPLACE_NAME:
        errors.append(f"marketplace.json: expected marketplace name {MARKETPLACE_NAME}.")
    owner = marketplace.get("owner")
    if not isinstance(owner, dict) or not isinstance(owner.get("name"), str) or not owner["name"].strip():
        errors.append("marketplace.json: owner.name is required.")
    entries = marketplace.get("plugins")
    if not isinstance(entries, list) or len(entries) != 1 or not isinstance(entries[0], dict):
        errors.append("marketplace.json: expected one local plugin entry.")
    else:
        entry = entries[0]
        if entry.get("name") != PLUGIN_NAME or entry.get("source") != "./":
            errors.append("marketplace.json: entry must name the plugin and use source ./.")
        if "skills" in entry or "agents" in entry:
            errors.append("marketplace.json: keep component paths in plugin.json only.")

    agent = root / AGENT_PATH
    if agent.resolve().is_relative_to(root) and agent.is_file():
        fields, body, frontmatter_errors = read_frontmatter(agent.read_text(encoding="utf-8"), "Claude agent")
        errors.extend(frontmatter_errors)
        if set(fields) != {"name", "description", "model", "tools"}:
            errors.append("Claude agent: expected name, description, model and tools fields.")
        if fields.get("name") != SKILL_NAME:
            errors.append("Claude agent: name must match the agent filename.")
        if not fields.get("description"):
            errors.append("Claude agent: delegation description is required.")
        if fields.get("model") != "fable":
            errors.append("Claude agent: configured model must be fable.")
        tools = [item.strip() for item in fields.get("tools", "").split(",")]
        if set(tools) != ADVISORY_TOOLS or len(tools) != len(ADVISORY_TOOLS):
            errors.append("Claude agent: tools must match the read/research-only advisory contract.")
        policy = "${CLAUDE_PLUGIN_ROOT}/" + (SKILL_PATH / "SKILL.md").as_posix()
        if policy not in body:
            errors.append("Claude agent: body must load the shared skill from the plugin root.")
    else:
        errors.append(f"Claude agent: missing definition at {AGENT_PATH.as_posix()}.")
    return errors


def validate_cases(data: object) -> list[str]:
    errors = []
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        return ["Evaluation data must have schema_version 1."]
    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        return ["Evaluation cases must be a nonempty list."]
    seen = set()
    for index, case in enumerate(cases):
        label = f"Evaluation case {index + 1}"
        if not isinstance(case, dict) or not REQUIRED_CASE_FIELDS <= case.keys():
            errors.append(f"{label}: required fields are missing.")
            continue
        identifier = case["id"]
        if not isinstance(identifier, str) or not identifier.strip():
            errors.append(f"{label}: id must be a nonempty string.")
        elif identifier in seen:
            errors.append(f"{label}: duplicate id {identifier}.")
        else:
            seen.add(identifier)
        if not isinstance(case["mode"], str) or case["mode"] not in MODES:
            errors.append(f"{label}: unsupported mode.")
        if not isinstance(case["prompt"], str) or not case["prompt"].strip():
            errors.append(f"{label}: prompt must be a nonempty string.")
        for field in ("context", "pass_criteria", "fail_criteria"):
            value = case[field]
            if not isinstance(value, list) or not value or any(
                not isinstance(item, str) or not item.strip() for item in value
            ):
                errors.append(f"{label}: {field} must contain nonempty strings.")
    return errors


def check_links(markdown: Path, allowed_root: Path) -> list[str]:
    errors = []
    # Code examples are not documentation links. Check this repo's inline links.
    text = re.sub(r"(?ms)^```.*?^```\s*$", "", markdown.read_text(encoding="utf-8"))
    for raw_target in LINK.findall(text):
        target = urlsplit(raw_target)
        if target.scheme or target.netloc or not target.path:
            continue
        resolved = (markdown.parent / unquote(target.path)).resolve()
        if not resolved.is_relative_to(allowed_root.resolve()):
            errors.append(f"{markdown.name}: link leaves package boundary: {raw_target}")
        elif not resolved.exists():
            errors.append(f"{markdown.name}: missing link target: {raw_target}")
    return errors


def validate(root: Path) -> list[str]:
    root = root.resolve()
    skill = root / SKILL_PATH
    main = skill / "SKILL.md"
    errors = []
    if not main.is_file():
        return ["SKILL.md is missing."]
    text = main.read_text(encoding="utf-8")
    fields, _, frontmatter_errors = read_frontmatter(text, "SKILL.md")
    errors.extend(frontmatter_errors)
    if set(fields) != {"name", "description"}:
        errors.append("SKILL.md: expected name and description frontmatter.")
    if fields.get("name") != SKILL_NAME:
        errors.append("SKILL.md: name must match its package folder.")
    if not fields.get("description"):
        errors.append("SKILL.md: description is empty.")
    errors.extend(validate_plugin(root))
    if len(text.splitlines()) > 500:
        errors.append("SKILL.md: move detail into references to stay below 500 lines.")
    for path in skill.rglob("*"):
        if path.is_symlink():
            errors.append(f"Skill contains a symbolic link: {path.relative_to(root)}")
    for markdown in root.rglob("*.md"):
        # .agents/skills holds a symlink to the skill itself; its files are checked at their real path.
        if {".git", ".agents"} & set(markdown.relative_to(root).parts):
            continue
        boundary = skill if markdown.is_relative_to(skill) else root
        errors.extend(check_links(markdown, boundary))
    try:
        data = json.loads((root / "evals" / "cases.json").read_text(encoding="utf-8"))
        errors.extend(validate_cases(data))
    except (OSError, ValueError) as error:
        errors.append(f"Cannot read evaluation cases: {error}")
    for svg in (root / "docs" / "images").glob("*.svg"):
        try:
            document = ET.parse(svg).getroot()
            if document.tag != "{http://www.w3.org/2000/svg}svg" or not document.get("viewBox"):
                errors.append(f"{svg.name}: expected SVG root with viewBox.")
        except ET.ParseError as error:
            errors.append(f"{svg.name}: invalid XML: {error}")
    return errors
