"""Presentation hints for DevKit-owned slash commands. The skill catalog stays intact."""
from collections import Counter
import os
from pathlib import Path


def mark_skill(command, skill_md, frontmatter):
    metadata = frontmatter.get("metadata")
    hermes = metadata.get("hermes") if isinstance(metadata, dict) else None
    if not isinstance(hermes, dict) or hermes.get("slash_suggest") is not False:
        return
    root = Path(os.environ.get("HERMES_CONTAINER_CUSTOM_SKILLS_PATH") or "/opt/custom-skills")
    try:
        resolved_root = root.resolve()
        if not skill_md.is_relative_to(root) and not skill_md.is_relative_to(resolved_root):
            return
        parts = skill_md.resolve().relative_to(resolved_root).parts
    except (OSError, RuntimeError, ValueError):
        return
    if len(parts) != 3:
        return
    category, directory, filename = parts
    if (not category.startswith((".", "_")) and directory.startswith("dev-")
            and frontmatter.get("name") == directory and filename == "SKILL.md"):
        command["devkit_slash_suggest"] = False


def suggested_items(commands):
    return ((name, info) for name, info in commands.items()
            if info.get("devkit_slash_suggest") is not False)


def mark_gateway_suggestions(skills, catalog):
    """Reapply visibility on the classic CLI, retaining every remote skill for exact dispatch.

    commands.catalog carries display rows separately from its skill routing map. Skill rows
    have no category. Subtract categorized rows by key so that a quick command sharing a
    hidden skill's name remains visible without also suggesting the skill.
    """
    count = catalog.get("skill_count")
    if not isinstance(count, int) or not 0 <= count < len(skills):
        return

    def keys(rows):
        return (row[0] for row in rows if isinstance(row, (list, tuple)) and
                len(row) == 2 and isinstance(row[0], str))

    rows = Counter(keys(catalog.get("pairs") or []))
    for category in catalog.get("categories") or []:
        if isinstance(category, dict):
            rows.subtract(keys(category.get("pairs") or []))
    visible = {name for name in skills if rows[name] > 0}
    # A peer with a different catalog layout keeps its native behavior.
    if len(visible) == count:
        for name in skills.keys() - visible:
            skills[name]["devkit_slash_suggest"] = False
