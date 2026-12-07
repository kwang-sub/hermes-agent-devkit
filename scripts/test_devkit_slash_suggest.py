"""Exercise the installed Hermes command UI and model tools against a temporary profile."""
import json
import os
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


BUNDLED = Path(__file__).resolve().parents[1] / "custom-skills"


def fixture_skill(root, name, *, suggest=None):
    manifest = root / name / "SKILL.md"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    setting = "" if suggest is None else f"metadata:\n  hermes:\n    slash_suggest: {str(suggest).lower()}\n"
    manifest.write_text(f"---\nname: {name}\ndescription: Fixture for {name}\n{setting}---\nFixture body: {name}\n")
    return manifest


def tui_candidates(query):
    from tui_gateway.command_discovery import slash_completions

    return {item["display"].strip() for item in slash_completions(query)["items"]}


def classic_candidates(cli, query):
    from hermes_cli.commands_completion import cli_slash_completer
    from prompt_toolkit.document import Document
    from prompt_toolkit.formatted_text import to_plain_text

    return {to_plain_text(item.display).strip()
            for item in cli_slash_completer(cli).get_completions(Document(query), None)}


class SlashSuggestionIntegrationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name) / "profile"
        self.personal = self.home / "skills"
        self.personal.mkdir(parents=True)
        self.owned = Path(temp.name) / "mounted-skills"
        shutil.copytree(BUNDLED, self.owned, ignore=shutil.ignore_patterns("__pycache__"))
        config = {"skills": {"external_dirs": [str(self.owned)],
                             "auto_load": ["dev-session-policy"]}}
        (self.home / "config.yaml").write_text(json.dumps(config))
        self.enterContext(patch.dict(os.environ, {
            "HERMES_HOME": str(self.home), "HERMES_CONTAINER_CUSTOM_SKILLS_PATH": str(self.owned)}))
        # The CLI otherwise leaves process-wide log handlers pointing at a deleted test profile.
        self.enterContext(patch("hermes_logging.setup_logging"))

    def test_command_picker_and_classic_completion_only_offer_direct_skills(self):
        from hermes_cli import gateway_plugin_commands
        from hermes_cli.cli_modal_mixin import CLIModalMixin
        from tui_gateway.command_discovery import _SLASH_COMPLETION_LIMIT, command_catalog

        fixture_skill(self.personal, "dev-personal-note", suggest=False)
        from hermes_yaml import safe_load

        expected = {"/dev-personal-note"}
        for manifest in self.owned.glob("*/*/SKILL.md"):
            skill = safe_load(manifest.read_text().split("---", 2)[1])
            if skill["metadata"]["hermes"]["slash_suggest"]:
                expected.add("/" + skill["name"])
        cli = SimpleNamespace(_command_available=lambda cmd: True, session_id="slash-ui-fixture")
        catalog = command_catalog()
        with self.subTest(surface="TUI command palette"):
            pairs = {name for name, _ in catalog["pairs"]}
            self.assertIn("/help", pairs)
            self.assertEqual(catalog["skill_count"], len(pairs.intersection(catalog["skills"])))
            self.assertEqual({name for name in pairs if name.startswith("/dev-")}, expected)
        with self.subTest(surface="TUI slash completion"):
            candidates = {s for s in tui_candidates("/dev") if s.startswith("/dev-")}
            self.assertTrue(candidates <= expected, candidates - expected)
            self.assertEqual(len(candidates), min(len(expected), _SLASH_COMPLETION_LIMIT))
            self.assertNotIn("/dev-db-query", tui_candidates("/dev-db-query"))
            self.assertNotIn("/dev-db-query", tui_candidates("/dev-change-review /dev-db-"))
        # The remote CLI consumes the real catalog over RPC. Only the transport is replaced.
        connection = SimpleNamespace(call_tagged=lambda *a, **kw: (catalog, 1), epoch=1)
        for gateway in (None, connection):
            with patch("hermes_cli.gateway_side.connection_for", return_value=gateway):
                with self.subTest(surface="classic completion", gateway=bool(gateway)):
                    candidates = classic_candidates(cli, "/dev")
                    self.assertEqual({s for s in candidates if s.startswith("/dev-")}, expected)
                with self.subTest(surface="classic command palette", gateway=bool(gateway)):
                    rows = CLIModalMixin._build_command_palette_entries(cli)
                    self.assertEqual({name for name, _, _ in rows if name.startswith("/dev-")}, expected)
                if gateway:
                    self.assertIn("/dev-db-query", gateway_plugin_commands.skills(cli))

    def test_model_tools_direct_routing_and_session_preload_keep_hidden_skills(self):
        from agent.prompt_builder import build_skills_system_prompt
        from agent.skill_commands import build_auto_load_prompt, build_skill_invocation_message
        from tools.skills_tool import skills_list, skill_view

        bundled = {path.parent.name: path.parent.parent.name for path in self.owned.glob("*/*/SKILL.md")}
        listing = json.loads(skills_list())
        self.assertTrue(listing["success"], listing)
        actual = {s["name"]: s["category"] for s in listing["skills"] if s["name"] in bundled}
        self.assertEqual(actual, bundled)
        self.assertEqual(actual["dev-git-init"], "git")
        data_skills = json.loads(skills_list(category="data"))["skills"]
        self.assertIn("dev-db-query", {s["name"] for s in data_skills})
        self.assertIn("dev-db-query", build_skills_system_prompt())
        view = json.loads(skill_view("dev-db-query"))
        self.assertTrue(view["success"], view)
        self.assertIn("dev-db-query", view["content"])
        self.assertIn("dev-db-query", build_skill_invocation_message("/dev-db-query", "SQL"))
        body, loaded, missing = build_auto_load_prompt()
        self.assertEqual((loaded, missing), (["dev-session-policy"], []))
        self.assertIn("dev-session-policy", body)

    def test_official_bundled_skills_keep_native_ui_and_model_access(self):
        from agent import skill_commands
        from hermes_constants import get_bundled_skills_dir
        from tools.skills_tool import skills_list, skill_view
        from tui_gateway.command_discovery import command_catalog

        distribution = get_bundled_skills_dir(Path(skill_commands.__file__).resolve().parents[1] / "skills")
        examples = {
            "productivity/pdf": "# PDF Skill",
            "productivity/microsoft-office": "# Microsoft Office Skill",
            "software-development/systematic-debugging": "# Systematic Debugging",
        }
        for relative in examples:
            shutil.copytree(distribution / relative, self.personal / relative)
        cli = SimpleNamespace(_command_available=lambda cmd: True)
        palette = dict(command_catalog()["pairs"])
        listed = {s["name"]: s["category"] for s in json.loads(skills_list())["skills"]}
        for relative, heading in examples.items():
            name = Path(relative).name
            command = "/" + name
            with self.subTest(skill=name):
                self.assertIn(command, palette)
                self.assertIn(command, tui_candidates(command))
                self.assertIn(command, classic_candidates(cli, command))
                self.assertEqual(listed[name], Path(relative).parent.name)
                self.assertIn(heading, json.loads(skill_view(name))["content"])
                self.assertIn(heading, skill_commands.build_skill_invocation_message(command))

    def test_remote_catalog_keeps_a_quick_command_sharing_a_hidden_skill_name(self):
        from hermes_cli import gateway_plugin_commands
        from tui_gateway.command_discovery import command_catalog

        name = "/dev-db-query"
        config = {"quick_commands": {"dev-db-query": {"type": "alias", "target": "/help",
                                                       "description": "My quick command"}}}
        catalog = command_catalog(load_cfg=lambda: config)
        self.assertEqual([desc for key, desc in catalog["pairs"] if key == name], ["My quick command"])
        connection = SimpleNamespace(call_tagged=lambda *a, **kw: (catalog, 1), epoch=1)
        cli = SimpleNamespace(_command_available=lambda cmd: True, session_id="collision")
        with patch("hermes_cli.gateway_side.connection_for", return_value=connection):
            self.assertIn(name, gateway_plugin_commands.skills(cli))
            self.assertNotIn(name, classic_candidates(cli, name))
            # A previous gateway lists both entries. Preserve that peer's native suggestions.
            shown = dict(catalog["pairs"])
            catalog["pairs"].extend([key, "Skill"] for key in catalog["skills"] if key not in shown or key == name)
            catalog["skill_count"] = len(catalog["skills"])
            gateway_plugin_commands.invalidate(cli)
            self.assertIn(name, classic_candidates(cli, name))

    def test_reload_updates_visibility_and_respects_skill_origin(self):
        from agent.skill_commands import reload_skills
        from tools.skills_tool import skills_list, skill_view

        new = "dev-new-optional"
        category = self.owned / "observability"
        fixture_skill(category, new)
        self.assertIn("/" + new, tui_candidates("/" + new))
        fixture_skill(category, new, suggest=False)
        reload_skills()
        self.assertNotIn("/" + new, tui_candidates("/" + new))
        self.assertTrue(json.loads(skill_view(new))["success"])
        self.assertIn(new, {s["name"] for s in json.loads(skills_list(category=category.name))["skills"]})

        # A higher-precedence personal skill can share even a hidden DevKit name.
        name = "dev-db-query"
        fixture_skill(self.personal, name, suggest=False)
        reload_skills()
        self.assertIn("/" + name, tui_candidates("/" + name))
        self.assertIn("Fixture body:", json.loads(skill_view(name))["content"])

    def test_only_devkit_skills_in_published_category_directories_are_marked(self):
        from agent.devkit_skill_suggestions import mark_skill

        name = "dev-extra-skill"
        metadata = {"name": name, "metadata": {"hermes": {"slash_suggest": False}}}
        for manifest in (self.owned / "_lib" / name / "SKILL.md",
                         self.owned / ".draft" / name / "SKILL.md",
                         self.owned / "backend" / name / "README.md",
                         self.owned / "backend" / "other-skill" / "SKILL.md",
                         self.owned / "backend" / name / "references" / "SKILL.md",
                         self.owned.parent / "third-party" / "backend" / name / "SKILL.md"):
            with self.subTest(manifest=manifest):
                command = {"name": name}
                mark_skill(command, manifest, metadata)
                self.assertNotIn("devkit_slash_suggest", command)


if __name__ == "__main__":
    unittest.main()
