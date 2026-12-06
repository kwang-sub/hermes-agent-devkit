#!/usr/bin/env python3
"""Require explicit legacy-Tirith or retired-Tirith upstream security contracts."""
import argparse
import ast
import importlib
import os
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

def resolve_core(root: Path) -> dict:
    # A partial current layout must not fall back to legacy modules.
    return CURRENT_CORE if any((root / name).is_file() for name in CURRENT_CORE) else CORE

def check(root: Path) -> str:
    for name, markers in resolve_core(root).items():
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

def check_runtime(root: Path) -> None:
    """Verify imports and profile guards inside the running Hermes interpreter."""
    mode = check(root)
    for name, markers in resolve_core(root).items():
        module_name = name.removesuffix(".py").replace("/", ".")
        module = importlib.import_module(module_name)
        for marker in markers:
            function = marker.removeprefix("def ").removesuffix("(")
            if not callable(getattr(module, function, None)):
                raise RuntimeError(f"missing runtime security guard: {module_name}.{function}")

    if mode == "legacy-tirith-patched":
        from hermes_constants import reset_hermes_home_override, set_hermes_home_override
        from tools.tirith_security import _devkit_only_analysis_incomplete, _devkit_tirith_subprocess_env
        before_home = os.environ.get("HOME")
        before_hermes_home = os.environ.get("HERMES_HOME")
        token = set_hermes_home_override("/tmp/devkit-security-probe")
        try:
            env = _devkit_tirith_subprocess_env()
            assert env.get("HERMES_HOME") == "/tmp/devkit-security-probe"
            assert env.get("HOME")
            assert os.environ.get("HOME") == before_home
            assert os.environ.get("HERMES_HOME") == before_hermes_home
            assert _devkit_only_analysis_incomplete([{"rule_id": "analysis_incomplete"}])
            assert not _devkit_only_analysis_incomplete([{"rule_id": "malware_package"}])
        finally:
            reset_hermes_home_override(token)
        print("legacy Tirith routed-profile guard contract valid")
    else:
        from hermes_cli.config_migrations import _RETIRED_TIRITH_KEYS
        assert "tirith_enabled" in _RETIRED_TIRITH_KEYS
        assert "tirith_fail_open" in _RETIRED_TIRITH_KEYS
        print("upstream retired Tirith; core approval guard contract valid")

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
    parser.add_argument("--runtime", action="store_true", help="also verify live module imports and routed-profile guards")
    args = parser.parse_args()
    if args.runtime:
        if not args.root or args.self_test:
            parser.error("--runtime requires --root and cannot be combined with --self-test")
        check_runtime(args.root)
    elif args.self_test:
        self_test()
    elif args.root:
        check(args.root)
    else:
        parser.error("provide --root or --self-test")
