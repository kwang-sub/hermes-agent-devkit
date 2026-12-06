#!/usr/bin/env python3
"""Require explicit legacy-Tirith or retired-Tirith upstream security contracts."""
import argparse
import ast
import tempfile
from pathlib import Path

CORE = {
    "tools/approval_detection.py": ("def detect_hardline_command(", "def detect_dangerous_command("),
    "tools/approval_floors.py": ("def _hardline_block_result(",),
}
# v0.23.6 relocated and split the approval implementation. Inspect the real
# implementation, not a compatibility shim or a mixture of two layouts.
CURRENT_CORE = {
    "approval/detection/patterns.py": CORE["tools/approval_detection.py"],
    "approval/floors.py": CORE["tools/approval_floors.py"],
}
MARKER = "DEVKIT_TIRITH_PROFILE_GUARD_V1"

def check(root: Path) -> str:
    current_present = any((root / name).is_file() for name in CURRENT_CORE)
    layout = CURRENT_CORE if current_present else CORE
    for name, markers in layout.items():
        path = root / name
        if not path.is_file():
            raise RuntimeError(f"missing core security implementation: {name}")
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=name)
        compile(tree, name, "exec")
        functions = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
        for marker in markers:
            function = marker.removeprefix("def ").removesuffix("(")
            if function not in functions:
                raise RuntimeError(f"missing core security guard: {name}: {marker}")
    legacy = root / "tools/tirith_security.py"
    if legacy.is_file():
        source = legacy.read_text(encoding="utf-8")
        ast.parse(source, filename=str(legacy))
        if MARKER not in source:
            raise RuntimeError("legacy Tirith exists but DevKit profile guard not applied")
        mode = "legacy-tirith-patched"
    else:
        migration = (root / "hermes_cli/config_migrations.py").read_text(encoding="utf-8")
        if "_RETIRED_TIRITH_KEYS" not in migration or "tirith_fail_open" not in migration:
            raise RuntimeError("Tirith absent without recognized upstream retirement contract")
        mode = "upstream-tirith-retired-core-approval"
    print(f"SECURITY_CONTRACT={mode}")
    return mode

def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, markers in CORE.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(marker + "value):\n    pass" for marker in markers), encoding="utf-8")
        path = root / "hermes_cli/config_migrations.py"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('_RETIRED_TIRITH_KEYS = ("tirith_fail_open",)\n', encoding="utf-8")
        assert check(root) == "upstream-tirith-retired-core-approval"
        legacy = root / "tools/tirith_security.py"
        legacy.write_text("# " + MARKER + "\n", encoding="utf-8")
        assert check(root) == "legacy-tirith-patched"
        legacy.write_text("# unpatched\n", encoding="utf-8")
        try:
            check(root)
        except RuntimeError:
            pass
        else:
            raise AssertionError("unpatched legacy guard must fail closed")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        migration = root / "hermes_cli/config_migrations.py"
        migration.parent.mkdir(parents=True)
        migration.write_text('_RETIRED_TIRITH_KEYS = ("tirith_fail_open",)\n', encoding="utf-8")
        for name, markers in CURRENT_CORE.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(marker + "value):\n    pass" for marker in markers), encoding="utf-8")
        assert check(root) == "upstream-tirith-retired-core-approval"
        # A missing canonical guard cannot fall back to a legacy implementation.
        for name, markers in CORE.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(marker + "value):\n    pass" for marker in markers), encoding="utf-8")
        current = root / "approval/floors.py"
        current.unlink()
        try:
            check(root)
        except RuntimeError:
            pass
        else:
            raise AssertionError("partial current layout must fail closed")
        current.write_text("# def _hardline_block_result(\n", encoding="utf-8")
        try:
            check(root)
        except RuntimeError:
            pass
        else:
            raise AssertionError("comment-only security guard must fail closed")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif args.root:
        check(args.root)
    else:
        parser.error("provide --root or --self-test")
