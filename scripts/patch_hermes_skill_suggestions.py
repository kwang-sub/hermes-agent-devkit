#!/usr/bin/env python3
"""Install the DevKit slash suggestion hooks after checking every upstream anchor."""
import argparse
from pathlib import Path
import sys


HELPER = "devkit_skill_suggestions.py"
COMMAND_PATH = '                         "skill_md_path": str(skill_md), "skill_dir": str(skill_md.parent)}'
CATALOG_ROW = '        cat.pairs.append([k, str(info.get("description", "Skill"))])'


EDITS = {
    "agent/skill_commands.py": [
        ("from hermes_constants import display_hermes_home",
         "from agent.devkit_skill_suggestions import mark_skill\nfrom hermes_constants import display_hermes_home"),
        (COMMAND_PATH, COMMAND_PATH + "\n    mark_skill(commands[cmd_key], skill_md, frontmatter)"),
    ],
    "hermes_cli/commands_completion.py": [
        ("from hermes_cli.commands import COMMANDS, SUBCOMMANDS",
         "from agent.devkit_skill_suggestions import suggested_items\nfrom hermes_cli.commands import COMMANDS, SUBCOMMANDS"),
        ("for cmd, info in skill_cmds.items():", "for cmd, info in suggested_items(skill_cmds):"),
        ("for cmd, info in self._iter_skill_commands().items():",
         "for cmd, info in suggested_items(self._iter_skill_commands()):"),
    ],
    "tui_gateway/command_discovery.py": [
        ("        self.pairs: list[list[str]] = []",
         "        self.pairs: list[list[str]] = []\n        self.offered_skill_count = 0"),
        (CATALOG_ROW, '        if info.get("devkit_slash_suggest") is not False:\n    ' + CATALOG_ROW +
         "\n            cat.offered_skill_count += 1"),
        ('"skill_count": len(skills)', '"skill_count": cat.offered_skill_count'),
    ],
    "hermes_cli/gateway_plugin_commands.py": [
        ("    served = (connection, epoch, session)",
         "    from agent.devkit_skill_suggestions import mark_gateway_suggestions\n"
         "    mark_gateway_suggestions(skills, catalog)\n    served = (connection, epoch, session)"),
    ],
    "hermes_cli/cli_modal_mixin.py": [
        ("            for cmd, info in sorted(_session_skill_commands(self).items()):",
         "            from agent.devkit_skill_suggestions import suggested_items\n"
         "            for cmd, info in sorted(suggested_items(_session_skill_commands(self))):"),
    ],
}


def apply(root, check_only):
    changes = {}
    root = root.resolve(strict=True)
    for relative, edits in EDITS.items():
        path = root / relative
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f"Missing or unsafe Hermes target: {relative}")
        original = path.read_text(encoding="utf-8")
        updated = original
        for old, new in edits:
            if updated.count(new) == 1 and old not in updated.replace(new, ""):
                continue
            if new in updated or updated.count(old) != 1:
                raise ValueError(f"Unsupported Hermes layout in {relative}: {old.strip()[:80]}")
            updated = updated.replace(old, new)
        compile(updated, relative, "exec")
        if updated != original:
            changes[path] = updated

    target = root / "agent" / HELPER
    if target.is_symlink() or (target.exists() and not target.is_file()):
        raise ValueError(f"Unsafe Hermes helper target: {target}")
    source = Path(__file__).with_name(HELPER).read_text(encoding="utf-8")
    compile(source, HELPER, "exec")
    if not target.exists() or target.read_text(encoding="utf-8") != source:
        changes[target] = source
    if check_only and changes:
        raise ValueError("Slash suggestion hooks are missing or outdated: " +
                         ", ".join(str(p.relative_to(root)) for p in changes))
    # Build invokes this through apply_optional_hermes_patch.py, which restores
    # every touched file if a write or post-install check fails.
    for path, contents in changes.items():
        path.write_text(contents, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hermes-root", type=Path, required=True)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    try:
        apply(args.hermes_root, args.check_only)
    except (OSError, SyntaxError, ValueError) as exc:
        print(f"[devkit] Slash suggestions: {exc}", file=sys.stderr)
        return 1
    print("[devkit] Slash suggestion hooks verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
