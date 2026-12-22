"""Shared scope fingerprints and PASS evidence for Maven and Gradle."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def safe_id(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in value)


def ensure_within_workspace(workspace: Path, raw: str) -> tuple[str, Path]:
    candidate = Path(raw)
    path = candidate.resolve() if candidate.is_absolute() else (workspace / candidate).resolve()
    try:
        relative = path.relative_to(workspace).as_posix()
    except ValueError as exc:
        raise ValueError(f"scope path escapes workspace: {raw}") from exc
    return relative, path


def resolved_scope_paths(
    workspace: Path, requested: list[str], auto_scope_paths: tuple[str, ...]
) -> list[tuple[str, Path]]:
    items: dict[str, Path] = {}
    for raw in requested:
        relative, path = ensure_within_workspace(workspace, raw)
        if not path.is_file():
            raise ValueError(f"scope path is not a file: {raw}")
        items[relative] = path
    for raw in auto_scope_paths:
        relative, path = ensure_within_workspace(workspace, raw)
        if path.is_file():
            items.setdefault(relative, path)
    return sorted(items.items())


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def scope_sha256(scope: list[tuple[str, Path]]) -> str:
    digest = hashlib.sha256()
    for relative, path in scope:
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def cached_helper_sha256(helper: Path) -> str:
    # The wrapper and its shared implementation both affect reuse decisions.
    common = Path(__file__).resolve()
    return scope_sha256([(helper.name, helper), (common.name, common)])


def request_sha256(payload: dict[str, object]) -> str:
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def evidence_path(root: Path, workspace: Path, request_sha: str) -> Path:
    return root / safe_id(workspace.name or "workspace") / f"{request_sha}.json"


def load_evidence(path: Path) -> dict[str, object] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def remove_evidence(path: Path) -> None:
    try:
        path.unlink()
    except FileNotFoundError:
        pass


def write_evidence(path: Path, data: dict[str, object], *, private: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    temp.write_text(
        json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    if private:
        temp.chmod(0o600)
    temp.replace(path)


def reusable_evidence(
    path: Path, request_sha: str, scope_sha: str, *, no_reuse: bool
) -> dict[str, object] | None:
    cached = None if no_reuse else load_evidence(path)
    if (
        cached
        and cached.get("status") == "PASS"
        and cached.get("request_sha256") == request_sha
        and cached.get("scope_sha256") == scope_sha
    ):
        return cached
    # A fresh failed run must never leave an older PASS available for reuse.
    remove_evidence(path)
    return None


def run_engine_streaming(cmd: list[str]) -> tuple[int, str, float]:
    """Stream engine output immediately while retaining it for evidence parsing."""
    started = time.monotonic()
    proc = subprocess.Popen(
        cmd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        bufsize=1,
    )
    captured: list[str] = []
    assert proc.stdout is not None
    with proc.stdout:
        for line in proc.stdout:
            captured.append(line)
            sys.stdout.write(line)
            sys.stdout.flush()
    returncode = proc.wait()
    return returncode, "".join(captured), time.monotonic() - started
