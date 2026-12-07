#!/usr/bin/env python3
from __future__ import annotations

import argparse
import fcntl
import json
import os
from pathlib import Path
import sys
import time

_CUSTOM_SKILLS_ROOT = Path(__file__).resolve().parents[3]
_PROCESS_EXECUTION_LIB = _CUSTOM_SKILLS_ROOT / '_lib'
if str(_PROCESS_EXECUTION_LIB) not in sys.path:
    sys.path.insert(0, str(_PROCESS_EXECUTION_LIB))

from process_execution import run_inherit

from node_environment_gate import EnvironmentGateError, validate_project_environment
from node_workspace import (
    DEFAULT_ROOT,
    WorkspaceError,
    prepare_isolated_package,
    resolve_cwd,
    resolve_package_root,
    workspace_key,
)


DEFAULT_LOCK_TIMEOUT = int(os.getenv("HERMES_NODE_WORKSPACE_LOCK_TIMEOUT_SECONDS", "600"))
DEFAULT_COMMAND_TIMEOUT = 600
PNPM_MUTATING_SUBCOMMANDS = {"i", "install", "add", "remove", "rm", "update", "dlx"}


class RuntimeErrorPolicy(RuntimeError):
    pass


def parse_args() -> tuple[argparse.Namespace, list[str]]:
    parser = argparse.ArgumentParser(
        description="Run existing project package-manager verification in the Linux isolated workspace."
    )
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--cwd", default=".", help="Command cwd relative to workspace")
    parser.add_argument("--lock-timeout", type=int, default=DEFAULT_LOCK_TIMEOUT)
    args, command = parser.parse_known_args()
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        parser.error("a command is required after --")
    return args, command


def command_basename(command: list[str]) -> str:
    name = Path(command[0]).name.lower()
    return "pnpm" if name == "pn" else name


def validate_pnpm_command(command: list[str], manager: str | None = None) -> None:
    """Compatibility name for the verification-only package-manager validator."""
    entry = command_basename(command)
    if entry not in {"npm", "pnpm", "yarn", "bun"} or (manager and entry != manager):
        raise RuntimeErrorPolicy(
            f"verification command must match the project's package manager ({manager or 'npm/pnpm/yarn/bun'}), got: {entry}"
        )
    # No install/add/update/publish/config or implicit package downloads through
    # this wrapper. Execute approved dependency operations via the terminal guard.
    subcommand = command[1].lower() if len(command) > 1 else ""
    if subcommand not in {"run", "run-script", "test", "exec"}:
        raise RuntimeErrorPolicy(
            f"dependency mutation or unsupported command '{entry} {subcommand}' must run through dev-node-dependencies/Tirith or the actual terminal guard, not node_runtime.py"
        )
    if subcommand == "exec" and entry != "pnpm":
        raise RuntimeErrorPolicy("use an existing project script; implicit exec downloads are not supported")
    if subcommand == "exec" and (len(command) < 3 or command[2].startswith("-")):
        raise RuntimeErrorPolicy("pnpm exec requires an explicit existing project executable")

def runtime_environment(paths: dict[str, Path | str | bool]) -> dict[str, str]:
    env = os.environ.copy()
    env.update(
        {
            "HERMES_NODE_ROOT": str(paths["node_root"]),
            "PNPM_HOME": str(paths["pnpm_home"]),
            "PNPM_STORE_DIR": str(paths["pnpm_store"]),
            "npm_config_store_dir": str(paths["pnpm_store"]),
            "npm_config_cache": str(Path(paths["node_root"]) / "npm-cache"),
            "YARN_CACHE_FOLDER": str(Path(paths["node_root"]) / "yarn-cache"),
            "BUN_INSTALL_CACHE_DIR": str(Path(paths["node_root"]) / "bun-cache"),
            "XDG_CACHE_HOME": str(paths["xdg_cache"]),
            "TMPDIR": str(paths["tmp"]),
            "NODE_REPL_HISTORY": str(Path(paths["package_state"]) / "node_repl_history"),
        }
    )
    # Project-managed pnpm versions live under the persistent PNPM_HOME. The
    # image bootstrap pnpm remains available through /usr/local/bin fallback.
    env["PATH"] = f"{paths['pnpm_home']}:{env.get('PATH', '')}"
    return env


def acquire_lock(lock_path: Path, timeout: int):
    if timeout < 1:
        raise RuntimeErrorPolicy("lock timeout must be >= 1 second")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    handle = lock_path.open("a+")
    deadline = time.monotonic() + timeout
    while True:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return handle
        except BlockingIOError:
            if time.monotonic() >= deadline:
                handle.close()
                raise RuntimeErrorPolicy(f"timed out waiting for Node workspace lock: {lock_path}")
            time.sleep(0.1)


def main() -> int:
    args, command = parse_args()
    try:
        workspace = Path(args.workspace).expanduser().resolve()
        if not workspace.is_dir():
            raise RuntimeErrorPolicy(f"workspace does not exist: {workspace}")
        source_cwd = resolve_cwd(workspace, args.cwd)
        source_package_root = resolve_package_root(workspace, source_cwd)
        environment_evidence = validate_project_environment(source_package_root)
        validate_pnpm_command(command, str(environment_evidence["package_manager"]))

        root = Path(os.getenv("HERMES_NODE_ROOT", str(DEFAULT_ROOT))).expanduser().resolve()
        key = workspace_key(workspace)
        lock_path = root / "locks" / f"workspace-{key}.lock"
        lock_handle = acquire_lock(lock_path, args.lock_timeout)
        try:
            paths = prepare_isolated_package(
                workspace,
                source_package_root,
                root=root,
            )
            isolated_package_root = Path(paths["isolated_package_root"])
            node_requirement = environment_evidence["node_requirement"]
            pnpm_requirement = environment_evidence["pnpm_requirement"]
            manifest = json.loads((isolated_package_root / "package.json").read_text(encoding="utf-8"))
            needs_dependencies = any(manifest.get(section) for section in
                                     ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"))
            if not paths["dependencies_ready"] and (needs_dependencies or environment_evidence["managed_pnpm"]):
                raise RuntimeErrorPolicy(
                    "isolated Node dependencies are not restored for the current project dependency fingerprint; "
                    "prepare with node_workspace.py and run the project\'s approved native restore command in the isolated directory, "
                    "then run node_workspace.py --mark-restored before verification"
                )
            env = runtime_environment(paths)

            print(f"NODE_RUNTIME_WORKSPACE={workspace}")
            print(f"NODE_RUNTIME_SOURCE_PACKAGE_ROOT={source_package_root}")
            print(f"NODE_RUNTIME_CWD={isolated_package_root}")
            print("NODE_RUNTIME_ENVIRONMENT_GATE=PASS")
            print("NODE_RUNTIME_SOURCE_VERIFICATION_POLICY=FORBIDDEN")
            print(f"NODE_RUNTIME_CANONICAL_LOCKFILE={environment_evidence['lockfile']}")
            print(f"NODE_RUNTIME_PNPM_BUILD_POLICY_FILE={environment_evidence['build_policy_file']}")
            print(
                "NODE_RUNTIME_PNPM_APPROVED_BUILDS="
                + (",".join(environment_evidence["approved_builds"]) if environment_evidence["approved_builds"] else "NONE")
            )
            print(f"NODE_RUNTIME_NODE_REQUIREMENT={node_requirement}")
            print(f"NODE_RUNTIME_PNPM_REQUIREMENT={pnpm_requirement}")
            print(f"NODE_RUNTIME_STATE_ROOT={paths['workspace_state']}")
            print(f"NODE_RUNTIME_PACKAGE_STATE={paths['package_state']}")
            print(f"NODE_RUNTIME_STORE={paths['pnpm_store']}")
            print(f"NODE_RUNTIME_DEPENDENCY_FINGERPRINT={paths['current_dependency_fingerprint']}")
            print(f"NODE_RUNTIME_LOCK={lock_path}")
            print(f"NODE_RUNTIME_PACKAGE_MANAGER={environment_evidence['package_manager']}")
            print("NODE_RUNTIME_OUTPUT_POLICY=linux-isolated-workspace;workspace-serialized")
            sys.stdout.flush()

            raw_timeout = os.getenv(
                "HERMES_NODE_COMMAND_TIMEOUT_SECONDS", str(DEFAULT_COMMAND_TIMEOUT)
            ).strip()
            try:
                command_timeout = int(raw_timeout)
            except ValueError as exc:
                raise RuntimeErrorPolicy(
                    "HERMES_NODE_COMMAND_TIMEOUT_SECONDS must be a positive integer"
                ) from exc
            if command_timeout < 1:
                raise RuntimeErrorPolicy(
                    "HERMES_NODE_COMMAND_TIMEOUT_SECONDS must be a positive integer"
                )
            print(f"NODE_RUNTIME_COMMAND_TIMEOUT_SECONDS={command_timeout}")
            sys.stdout.flush()

            result = run_inherit(
                command,
                cwd=isolated_package_root,
                env=env,
                timeout_seconds=command_timeout,
            )
            if result.timed_out:
                print("NODE_RUNTIME_STATUS=BLOCKED", file=sys.stderr)
                print("NODE_RUNTIME_BLOCKER_CLASS=NODE_COMMAND_TIMEOUT", file=sys.stderr)
                print(
                    f"NODE_RUNTIME_BLOCKER=command exceeded {command_timeout} seconds",
                    file=sys.stderr,
                )
                return 2
        finally:
            fcntl.flock(lock_handle.fileno(), fcntl.LOCK_UN)
            lock_handle.close()
        return int(result.returncode or 0)
    except EnvironmentGateError as exc:
        print("NODE_RUNTIME_STATUS=BLOCKED", file=sys.stderr)
        print(f"NODE_RUNTIME_BLOCKER_CLASS={exc.blocker_class}", file=sys.stderr)
        print("NODE_RUNTIME_SOURCE_VERIFICATION_POLICY=FORBIDDEN", file=sys.stderr)
        print(f"NODE_RUNTIME_BLOCKER={exc}", file=sys.stderr)
        return 2
    except (RuntimeErrorPolicy, WorkspaceError) as exc:
        print(f"NODE_RUNTIME_STATUS=BLOCKED\nNODE_RUNTIME_BLOCKER={exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"NODE_RUNTIME_STATUS=BLOCKED\nNODE_RUNTIME_BLOCKER={type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
