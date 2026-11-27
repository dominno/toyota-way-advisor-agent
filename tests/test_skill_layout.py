"""The repository ships one self-contained skill plus a separate Claude agent; installers copy the skill as is."""

import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from support import EXAMPLE, ROOT, SCRIPT, SKILL, SKILL_NAME
from repository_checks import check_links, read_frontmatter, validate, validate_cases, validate_plugin
from toyota_advisor import VERSION


class RepositoryLayoutTests(unittest.TestCase):
    def test_repository_passes_structural_validation(self):
        self.assertEqual(validate(ROOT), [])

    def test_codex_skill_path_is_a_relative_symlink_to_the_skill(self):
        link = ROOT / ".agents/skills" / SKILL_NAME
        if os.name == "nt" and not link.is_symlink():
            self.skipTest("checkout without symlink support")
        self.assertTrue(link.is_symlink())
        self.assertEqual(Path(os.readlink(link)).as_posix(), f"../../.claude/skills/{SKILL_NAME}")
        self.assertEqual(link.resolve(), SKILL.resolve())

    def test_versions_agree(self):
        plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["version"], VERSION)
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertRegex(changelog, rf"(?m)^## {re.escape(VERSION)} — \d{{4}}-\d{{2}}-\d{{2}}$")
        result = subprocess.run([sys.executable, str(SCRIPT), "--version"], capture_output=True, text=True)
        self.assertEqual(result.stdout.split(), ["advisor_runtime.py", VERSION])

    def test_skill_bundles_the_repository_license(self):
        self.assertEqual((SKILL / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())


class PortableSkillTests(unittest.TestCase):
    """A skills CLI or manual install copies the skill directory; it must work on its own."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def run_script(self, script, *args):
        return subprocess.run([sys.executable, str(script), *map(str, args)],
                              cwd=self.root, capture_output=True, text=True)

    def test_copied_skill_runs_outside_checkout_with_spaces(self):
        destination = self.root / "another project" / ".agents/skills" / SKILL_NAME
        shutil.copytree(SKILL, destination)
        self.assertEqual((destination / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
        for markdown in destination.rglob("*.md"):
            self.assertEqual(check_links(markdown, destination), [])
        script = destination / "scripts/advisor_runtime.py"
        case = self.root / "private cases" / "new case.json"
        initialized = self.run_script(script, "init", case)
        self.assertEqual(initialized.returncode, 0, initialized.stderr)
        self.assertEqual(json.loads(case.read_text())["schema_version"], 1)
        checked = self.run_script(script, "check", destination / EXAMPLE.relative_to(SKILL), "--gate", "experiment")
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertTrue(json.loads(checked.stdout)["allowed"])
        self.assertEqual(list(destination.rglob("__pycache__")), [])
        # A skill-only installation carries no Claude agent definition.
        self.assertFalse((destination.parents[1] / "agents" / f"{SKILL_NAME}.md").exists())

    @unittest.skipUnless(hasattr(os, "symlink"), "symlinks unavailable")
    def test_linked_skill_resolves_its_own_package(self):
        link = self.root / "linked" / SKILL_NAME
        link.parent.mkdir()
        link.symlink_to(SKILL, target_is_directory=True)
        result = self.run_script(link / "scripts/advisor_runtime.py", "check", EXAMPLE, "--gate", "closure")
        self.assertEqual(result.returncode, 0, result.stderr)


class PluginPackagingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "plugin with spaces"
        self.root.mkdir()
        for folder in (".claude-plugin", ".claude"):
            shutil.copytree(ROOT / folder, self.root / folder, ignore=shutil.ignore_patterns("__pycache__"))
        self.plugin_path = self.root / ".claude-plugin/plugin.json"
        self.marketplace_path = self.root / ".claude-plugin/marketplace.json"
        self.agent_path = self.root / ".claude/agents/toyota-way-advisor.md"

    def update_manifest(self, path, **changes):
        value = json.loads(path.read_text())
        value.update(changes)
        path.write_text(json.dumps(value))

    def test_bundled_plugin_and_agent_contract_passes(self):
        self.assertEqual(validate_plugin(self.root), [])

    def test_declared_components_must_exist(self):
        self.agent_path.unlink()
        shutil.rmtree(self.root / ".claude/skills/toyota-way-advisor")
        errors = validate_plugin(self.root)
        self.assertTrue(any("missing agent Markdown" in error for error in errors))
        self.assertTrue(any("missing skill directory" in error for error in errors))

    def test_declared_component_cannot_escape_the_plugin_root(self):
        outside = self.root.parent / "outside.md"
        outside.write_text("Not a bundled component")
        self.update_manifest(self.plugin_path, agents=["./../outside.md"])
        self.assertTrue(any("escapes the plugin root" in error for error in validate_plugin(self.root)))

    def test_component_symlink_cannot_escape_the_plugin_root(self):
        outside = self.root.parent / "outside.md"
        outside.write_text(self.agent_path.read_text())
        self.agent_path.unlink()
        self.agent_path.symlink_to(outside)
        self.assertTrue(any("escapes the plugin root" in error for error in validate_plugin(self.root)))

    def test_marketplace_identity_and_local_source_must_match(self):
        original = self.marketplace_path.read_text()
        mutations = [
            {"name": "unrelated-marketplace"},
            {"plugins": [{"name": "unrelated-plugin", "source": "./"}]},
            {"plugins": [{"name": "toyota-way", "source": "./different-plugin"}]},
            {"plugins": [{"name": "toyota-way", "source": "./", "skills": ["./other-skills"]}]},
        ]
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                self.marketplace_path.write_text(original)
                self.update_manifest(self.marketplace_path, **mutation)
                self.assertTrue(any("marketplace.json:" in error for error in validate_plugin(self.root)))

    def test_agent_requires_delegation_metadata_and_shared_policy(self):
        original = self.agent_path.read_text()
        mutations = [
            original.replace("name: toyota-way-advisor", "name: another-agent", 1),
            original.replace("model: fable", "model: inherit", 1),
            original.replace("tools: Read", "tools: Bash, Read", 1),
            original.replace("description:", "summary:", 1),
            original.replace("${CLAUDE_PLUGIN_ROOT}/.claude/skills/toyota-way-advisor/SKILL.md", "unavailable/SKILL.md"),
        ]
        for modified in mutations:
            with self.subTest(modified=modified[:180]):
                self.assertNotEqual(original, modified)
                self.agent_path.write_text(modified)
                self.assertTrue(any("Claude agent:" in error for error in validate_plugin(self.root)))

    def test_frontmatter_rejects_unsupported_yaml_instead_of_guessing(self):
        for frontmatter in (
            'name: "quoted-name"',
            "description: >\n  block text",
            "tools:\n  - Read",
            "name: first\nname: duplicate",
            "description: invalid: scalar",
        ):
            with self.subTest(frontmatter=frontmatter):
                _, _, errors = read_frontmatter(f"---\n{frontmatter}\n---\nBody", "fixture")
                self.assertTrue(errors)

    def test_malformed_or_nonobject_manifests_report_failures(self):
        for path in (self.plugin_path, self.marketplace_path):
            original = path.read_text()
            for content in ("{", "[]", "null"):
                with self.subTest(path=path.name, content=content):
                    path.write_text(content)
                    errors = validate_plugin(self.root)
                    self.assertTrue(any(f"Cannot read {path.name}" in error for error in errors))
            path.write_text(original)


class ValidationTests(unittest.TestCase):
    def test_rejects_missing_and_nonportable_references(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            skill = root / "skill"
            skill.mkdir()
            (root / "outside.md").write_text("exists outside bundle")
            main = skill / "SKILL.md"
            main.write_text("[Missing](missing.md)\n[Outside](../outside.md)\n")
            errors = check_links(main, skill)
            self.assertEqual(len(errors), 2)
            self.assertTrue(any("missing link" in error for error in errors))
            self.assertTrue(any("boundary" in error for error in errors))

    def test_rejects_duplicate_case_ids(self):
        data = json.loads((ROOT / "evals" / "cases.json").read_text())
        data["cases"].append(copy.deepcopy(data["cases"][0]))
        self.assertTrue(any("duplicate id" in error for error in validate_cases(data)))

    def test_rejects_empty_behavior_criteria(self):
        data = json.loads((ROOT / "evals" / "cases.json").read_text())
        data["cases"][0]["pass_criteria"] = []
        self.assertTrue(any("pass_criteria" in error for error in validate_cases(data)))


if __name__ == "__main__":
    unittest.main()
