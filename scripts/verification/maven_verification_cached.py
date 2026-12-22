#!/usr/bin/env python3
"""Reuse a Maven PASS only when the approved request and executable scope are unchanged.

The bounded execution remains in maven_verification.py. This wrapper adds the
same fingerprint/evidence reuse layer used by Gradle without persisting raw
Maven arguments that may contain credentials.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

_VERIFICATION_DIR = str(Path(__file__).resolve().parent)
if _VERIFICATION_DIR not in sys.path:
    sys.path.insert(0, _VERIFICATION_DIR)

import verification_common as common

DEFAULT_EVIDENCE_ROOT = Path(
    os.getenv("HERMES_MAVEN_CACHED_EVIDENCE_ROOT", "/opt/data/maven/verification-evidence")
)
AUTO_SCOPE_PATHS = (
    ".hermes/toolchain.env",
    "mvnw",
    ".mvn/wrapper/maven-wrapper.properties",
    ".mvn/maven.config",
    ".mvn/jvm.config",
    "pom.xml",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--no-reuse", action="store_true", help="Run fresh when verification depends on external state")
    parser.add_argument("--wrapper", default="./mvnw")
    parser.add_argument(
        "--mode",
        required=True,
        choices=("COMPILE", "TARGETED_TEST", "PACKAGE", "VERIFY"),
    )
    parser.add_argument(
        "--scope-path",
        action="append",
        default=[],
        required=True,
        help="Executable production/test/build path covered by this verification; repeatable.",
    )
    parser.add_argument("--timeout-seconds", type=int)
    parser.add_argument(
        "--engine",
        default=str(Path(__file__).resolve().with_name("maven_verification.py")),
    )
    parser.add_argument("--evidence-root", default=str(DEFAULT_EVIDENCE_ROOT))
    parser.add_argument("args", nargs=argparse.REMAINDER)
    return parser.parse_args()


def args_sha256(arguments: list[str]) -> str:
    encoded = json.dumps(arguments, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def runtime_output_sha256() -> str:
    """Fingerprint deployed launcher and core extension, not only source paths."""
    repo = Path(__file__).resolve().parents[2]
    candidates = (
        (Path("/usr/local/bin/hermes-maven"), repo / "scripts/hermes-maven"),
        (
            Path("/usr/local/share/hermes-maven-output/HermesOutputLifecycleParticipant.java"),
            repo / "scripts/maven-output-extension/HermesOutputLifecycleParticipant.java",
        ),
        (
            Path("/usr/local/share/hermes-maven-output/components.xml"),
            repo / "scripts/maven-output-extension/components.xml",
        ),
    )
    digest = hashlib.sha256()
    for deployed, fallback in candidates:
        selected = deployed if deployed.is_file() else fallback
        digest.update(selected.name.encode("utf-8"))
        digest.update(b"\\0")
        digest.update(common.sha256_file(selected).encode("ascii") if selected.is_file() else b"missing")
        digest.update(b"\\0")
    return digest.hexdigest()


def request_sha256(
    *,
    workspace: Path,
    mode: str,
    wrapper: str,
    arguments_sha: str,
    scope_paths: list[str],
    engine_sha: str,
    helper_sha: str,
) -> str:
    payload = {
        "task_id": (os.getenv("HERMES_KANBAN_TASK") or "no-task").strip() or "no-task",
        "workspace": str(workspace),
        "mode": mode,
        "wrapper": wrapper,
        "arguments_sha256": arguments_sha,
        "scope_paths": scope_paths,
        "engine_sha256": engine_sha,
        "cached_helper_sha256": helper_sha,
        # Old PASS evidence from source-mounted target builds must not be reused
        # after switching to Linux-only outputs; cache keys track active runtime.
        "output_policy": "MAVEN_INTERNAL_BUILDS_V1",
        "output_root": os.getenv("HERMES_MAVEN_BUILD_ROOT", "/opt/data/maven/builds"),
        "output_runtime_sha256": runtime_output_sha256(),
    }
    return common.request_sha256(payload)


def parse_field(output: str, name: str) -> str | None:
    matches = re.findall(rf"(?m)^{re.escape(name)}=(.*)$", output)
    return matches[-1].strip() if matches else None


def main() -> int:
    total_started = time.monotonic()
    options = parse_args()
    arguments = options.args[1:] if options.args[:1] == ["--"] else options.args
    if not arguments:
        print("ERROR: provide the approved Maven command after --", file=sys.stderr)
        return 2

    workspace = Path(options.workspace).resolve()
    engine = Path(options.engine).resolve()
    helper = Path(__file__).resolve()
    evidence_root = Path(options.evidence_root)

    if not workspace.is_dir():
        print(f"ERROR: workspace does not exist: {workspace}", file=sys.stderr)
        return 2
    if not engine.is_file():
        print(f"ERROR: Maven verification engine is missing: {engine}", file=sys.stderr)
        return 2
    if not evidence_root.is_absolute():
        print("ERROR: evidence root must be absolute", file=sys.stderr)
        return 2
    if options.timeout_seconds is not None and options.timeout_seconds <= 0:
        print("ERROR: timeout must be a positive integer", file=sys.stderr)
        return 2

    try:
        scope = common.resolved_scope_paths(workspace, options.scope_path, AUTO_SCOPE_PATHS)
        before_sha = common.scope_sha256(scope)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    arguments_sha = args_sha256(arguments)
    request_sha = request_sha256(
        workspace=workspace,
        mode=options.mode,
        wrapper=options.wrapper,
        arguments_sha=arguments_sha,
        scope_paths=[relative for relative, _ in scope],
        engine_sha=common.sha256_file(engine),
        helper_sha=common.cached_helper_sha256(helper),
    )
    evidence = common.evidence_path(evidence_root, workspace, request_sha)

    print(f"VERIFICATION_REQUEST_SHA256={request_sha}")
    print(f"VERIFICATION_SCOPE_SHA256={before_sha}")
    print("VERIFICATION_SCOPE_PATHS=" + ",".join(relative for relative, _ in scope))
    print(f"MAVEN_ARGUMENTS_SHA256={arguments_sha}")

    cached = common.reusable_evidence(evidence, request_sha, before_sha, no_reuse=options.no_reuse)
    if cached:
        print("VERIFICATION_PHASE_START=CACHE_REUSE")
        print("VERIFICATION_PHASE_END=CACHE_REUSE")
        print("VERIFICATION_PHASE_RESULT=PASS")
        print("VERIFICATION_PHASE_DURATION_SECONDS=0.0")
        print("VERIFICATION_EVIDENCE=REUSED")
        print("PRIMARY_REUSED=true")
        print("MAVEN_STATUS=PASS")
        print("MAVEN_BLOCKER=NONE")
        print(f"MAVEN_EVIDENCE={evidence}")
        if cached.get("primary_log"):
            print(f"MAVEN_LOG={cached['primary_log']}")
        if cached.get("primary_elapsed_seconds") is not None:
            print(f"PRIMARY_ORIGINAL_DURATION_SECONDS={cached['primary_elapsed_seconds']}")
        print(f"VERIFICATION_TOTAL_DURATION_SECONDS={time.monotonic() - total_started:.1f}")
        return 0

    cmd = [
        sys.executable,
        str(engine),
        "--workspace",
        str(workspace),
        "--wrapper",
        options.wrapper,
        "--mode",
        options.mode,
    ]
    if options.timeout_seconds is not None:
        cmd.extend(["--timeout-seconds", str(options.timeout_seconds)])
    cmd.append("--")
    cmd.extend(arguments)

    print(f"VERIFICATION_PHASE_START={options.mode}", flush=True)
    returncode, output, duration = common.run_engine_streaming(cmd)
    status = parse_field(output, "MAVEN_STATUS") or ("PASS" if returncode == 0 else "BLOCKED")
    blocker = parse_field(output, "MAVEN_BLOCKER") or ("NONE" if status == "PASS" else "MAVEN_BUILD_OR_TEST_FAILED")
    print(f"VERIFICATION_PHASE_END={options.mode}")
    print(f"VERIFICATION_PHASE_RESULT={status}")
    print(f"VERIFICATION_PHASE_DURATION_SECONDS={duration:.1f}")

    try:
        after_sha = common.scope_sha256(scope)
    except OSError as exc:
        print(f"ERROR: failed to fingerprint verification scope after run: {exc}", file=sys.stderr)
        return 2

    if after_sha != before_sha:
        common.remove_evidence(evidence)
        print("VERIFICATION_EVIDENCE=INVALIDATED")
        print("VERIFICATION_SCOPE_CHANGED_DURING_RUN=true")
        print(f"VERIFICATION_SCOPE_SHA256_AFTER={after_sha}")
        print("MAVEN_STATUS=BLOCKED")
        print("MAVEN_BLOCKER=SOURCE_CHANGED_DURING_VERIFICATION")
        print("FRESH_VERIFICATION_REQUIRED=true")
        print("PRIMARY_REUSED=false")
        print(f"VERIFICATION_TOTAL_DURATION_SECONDS={time.monotonic() - total_started:.1f}")
        return 2

    if returncode == 0 and status == "PASS" and blocker == "NONE":
        primary_evidence = parse_field(output, "MAVEN_EVIDENCE")
        primary_log = parse_field(output, "MAVEN_LOG")
        primary_elapsed = parse_field(output, "MAVEN_ELAPSED_SECONDS")
        common.write_evidence(
            evidence,
            {
                "status": "PASS",
                "created_at_utc": datetime.now(timezone.utc).isoformat(),
                "request_sha256": request_sha,
                "scope_sha256": before_sha,
                "scope_paths": [relative for relative, _ in scope],
                "mode": options.mode,
                "wrapper": options.wrapper,
                "arguments_sha256": arguments_sha,
                "engine_sha256": common.sha256_file(engine),
                "primary_evidence": primary_evidence,
                "primary_log": primary_log,
                "primary_elapsed_seconds": primary_elapsed,
            },
            private=True,
        )
        print("VERIFICATION_EVIDENCE=EXECUTED")
        print("PRIMARY_REUSED=false")
        print("FRESH_VERIFICATION_REQUIRED=false")
        print(f"MAVEN_CACHED_EVIDENCE={evidence}")
        print(f"MAVEN_EVIDENCE={evidence}")
        print(f"VERIFICATION_TOTAL_DURATION_SECONDS={time.monotonic() - total_started:.1f}")
        return 0

    common.remove_evidence(evidence)
    print("VERIFICATION_EVIDENCE=NOT_REUSABLE")
    print("PRIMARY_REUSED=false")
    print("FRESH_VERIFICATION_REQUIRED=true")
    print(f"VERIFICATION_TOTAL_DURATION_SECONDS={time.monotonic() - total_started:.1f}")
    return returncode or 2


if __name__ == "__main__":
    raise SystemExit(main())
