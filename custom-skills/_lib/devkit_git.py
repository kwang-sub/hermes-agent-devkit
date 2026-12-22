"""Git 게시와 정리에서 공용으로 쓰는 명령 실행 및 줄바꿈 검사."""

from __future__ import annotations

from pathlib import Path
import subprocess


def emit(key: str, value: object) -> None:
    if value is None:
        value = ""
    print(f"{key}={value}")


def _normalize_crlf(value: bytes) -> bytes:
    return value.replace(b"\r\n", b"\n")


def _looks_utf8_text(value: bytes) -> bool:
    if b"\x00" in value:
        return False
    try:
        value.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


class GitChecks:
    def __init__(self, error_type: type[RuntimeError]) -> None:
        self.error_type = error_type

    def run(
        self,
        args: list[str],
        *,
        cwd: Path,
        check: bool = True,
        text: bool = True,
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess:
        completed = subprocess.run(
            args,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=text,
            env=env,
        )
        if check and completed.returncode != 0:
            stdout = completed.stdout if text else completed.stdout.decode("utf-8", "replace")
            stderr = completed.stderr if text else completed.stderr.decode("utf-8", "replace")
            detail = (stdout + "\n" + stderr).strip()
            raise self.error_type(f"command failed ({completed.returncode}): {' '.join(args)}\n{detail}")
        return completed

    def head_sha(self, root: Path) -> str:
        return self.run(["git", "rev-parse", "HEAD"], cwd=root).stdout.strip()

    def _index_blob(self, root: Path, path: str) -> bytes | None:
        result = self.run(["git", "show", f":{path}"], cwd=root, check=False, text=False)
        if result.returncode != 0:
            return None
        return result.stdout

    def is_eol_only_worktree_change(
        self,
        root: Path,
        row: tuple[str, str, str | None],
    ) -> bool:
        status, path, original = row
        if status != " M" or original is not None:
            return False
        target = root / path
        if not target.is_file() or target.is_symlink():
            return False
        index = self._index_blob(root, path)
        if index is None:
            return False
        worktree = target.read_bytes()
        if index == worktree:
            return False
        if not (_looks_utf8_text(index) and _looks_utf8_text(worktree)):
            return False
        return _normalize_crlf(index) == _normalize_crlf(worktree)
