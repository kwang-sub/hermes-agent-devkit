#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path
import subprocess
import tempfile
import zipfile


HERMES_JAVA = Path(__file__).resolve().parent / "hermes-java"


def make_executable(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    path.chmod(0o755)


def make_gradle_zip(base: Path, version: str = "8.7") -> tuple[Path, str]:
    source = base / f"gradle-{version}"
    gradle = source / "bin/gradle"
    make_executable(
        gradle,
        "#!/usr/bin/env bash\n"
        'printf "MANAGED\\n" > "$HERMES_JAVA_TEST_LOG"\n'
        'printf "GRADLE_USER_HOME=%s\\n" "$GRADLE_USER_HOME" >> "$HERMES_JAVA_TEST_LOG"\n'
        'printf "%s\\n" "$@" >> "$HERMES_JAVA_TEST_LOG"\n',
    )
    archive = base / f"gradle-{version}-bin.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        for path in source.rglob("*"):
            if not path.is_file():
                continue
            arcname = path.relative_to(base).as_posix()
            info = zipfile.ZipInfo.from_file(path, arcname)
            if os.access(path, os.X_OK):
                info.external_attr = (0o100755 << 16)
            zf.writestr(info, path.read_bytes())
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    return archive, digest


def make_repo(
    base: Path,
    *,
    properties_newline: str = "\n",
    checksum: bool = True,
) -> tuple[Path, dict[str, str], Path, Path]:
    repo = base / "project"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)

    java_home = base / "jdk"
    make_executable(java_home / "bin/java", "#!/usr/bin/env bash\nexit 0\n")

    (repo / ".hermes").mkdir()
    (repo / ".hermes/toolchain.env").write_text(
        f"JAVA_HOME={java_home}\n",
        encoding="utf-8",
    )

    make_executable(
        repo / "gradlew",
        "#!/usr/bin/env bash\n"
        'echo "WRAPPER_SHOULD_NOT_RUN" >&2\n'
        "exit 99\n",
    )

    archive, digest = make_gradle_zip(base)
    wrapper_dir = repo / "gradle/wrapper"
    wrapper_dir.mkdir(parents=True)
    lines = [f"distributionUrl={archive.as_uri()}"]
    if checksum:
        lines.append(f"distributionSha256Sum={digest}")
    (wrapper_dir / "gradle-wrapper.properties").write_text(
        properties_newline.join(lines) + properties_newline,
        encoding="utf-8",
        newline="",
    )

    log = base / "execution.log"
    gradle_root = base / "gradle-root"
    env = os.environ.copy()
    env.update(
        {
            "HERMES_GRADLE_ROOT": str(gradle_root),
            "GRADLE_USER_HOME": str(repo / ".gradle-home"),
            "HERMES_JAVA_TEST_LOG": str(log),
        }
    )

    subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Hermes Java Test"], cwd=repo, check=True)
    subprocess.run(["git", "add", "gradlew", "gradle/wrapper/gradle-wrapper.properties"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "fixture"], cwd=repo, check=True)
    return repo, env, log, archive


def make_linked_worktree(repo: Path, base: Path) -> Path:
    linked = base / "linked-project"
    subprocess.run(
        ["git", "worktree", "add", "-q", "-b", "feature/linked-toolchain-test", str(linked), "HEAD"],
        cwd=repo,
        check=True,
    )
    return linked


def run_gradle(repo: Path, env: dict[str, str], *options: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(HERMES_JAVA), "./gradlew", *options, "test", "--tests", "*SmfpLog*"],
        cwd=repo,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


def assert_common_arguments(log: str, gradle_root: Path) -> None:
    assert log.startswith("MANAGED\n"), log
    assert f"GRADLE_USER_HOME={gradle_root / 'user-home'}" in log, log
    assert "--project-cache-dir" in log, log
    assert str(gradle_root / "project-cache") in log, log
    assert "test" in log, log
    assert "--tests" in log, log
    assert "*SmfpLog*" in log, log


def test_linked_worktree_uses_primary_toolchain_without_local_metadata() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        repo, env, log, _archive = make_repo(base)
        linked = make_linked_worktree(repo, base)

        assert (repo / ".hermes/toolchain.env").is_file()
        assert not (linked / ".hermes/toolchain.env").exists()

        result = run_gradle(linked, env)

        assert result.returncode == 0, result.stderr
        assert "missing canonical" not in result.stderr
        assert f"/builds/{linked.name}-" in result.stderr, result.stderr
        assert_common_arguments(log.read_text(encoding="utf-8"), Path(env["HERMES_GRADLE_ROOT"]))

        stale = linked / ".hermes/toolchain.env"
        stale.parent.mkdir()
        stale.write_text("JAVA_HOME=/definitely/stale-linked-worktree-jdk\n", encoding="utf-8")
        log.unlink()

        stale_result = run_gradle(linked, env)

        assert stale_result.returncode == 0, stale_result.stderr
        assert_common_arguments(log.read_text(encoding="utf-8"), Path(env["HERMES_GRADLE_ROOT"]))


def test_non_git_project_uses_nearest_hermes_toolchain() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        repo, env, log, _archive = make_repo(base)
        shutil.rmtree(repo / ".git")

        result = run_gradle(repo, env)

        assert result.returncode == 0, result.stderr
        assert "no Hermes Non-Git toolchain" not in result.stderr
        assert_common_arguments(log.read_text(encoding="utf-8"), Path(env["HERMES_GRADLE_ROOT"]))


def test_cache_miss_downloads_and_runs_exact_distribution() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        repo, env, log, _archive = make_repo(base)
        result = run_gradle(repo, env)
        assert result.returncode == 0, result.stderr
        assert "Gradle cache miss; downloading" in result.stderr, result.stderr
        gradle_root = Path(env["HERMES_GRADLE_ROOT"])
        managed = gradle_root / "distributions/gradle-8.7-bin/gradle-8.7/bin/gradle"
        assert managed.is_file(), managed
        assert_common_arguments(log.read_text(encoding="utf-8"), gradle_root)
        assert not (repo / ".gradle-home").exists()


def test_project_cache_is_stable_per_workspace_and_respects_override() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        repo, env, log, _ = make_repo(base)
        other = shutil.copytree(repo, base / "other" / repo.name)
        root = base / "cache"
        env["HERMES_GRADLE_PROJECT_CACHE_ROOT"] = str(root)

        def cache_path(workspace: Path, *options: str) -> Path:
            result = run_gradle(workspace, env, *options)
            assert result.returncode == 0, result.stderr
            args = log.read_text(encoding="utf-8").splitlines()
            assert args.count("--project-cache-dir") == 1 and "test" in args, args
            return Path(args[args.index("--project-cache-dir") + 1])

        first = cache_path(repo)
        assert first.is_dir() and first.parent == root
        assert cache_path(repo) == first
        assert cache_path(other) != first
        custom = base / "custom-cache"
        assert cache_path(repo, "--project-cache-dir", str(custom)) == custom


def test_cache_hit_runs_without_source_archive() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        repo, env, log, archive = make_repo(base)
        first = run_gradle(repo, env)
        assert first.returncode == 0, first.stderr
        archive.unlink()
        log.unlink()
        second = run_gradle(repo, env)
        assert second.returncode == 0, second.stderr
        assert "Gradle cache miss; downloading" not in second.stderr
        assert_common_arguments(log.read_text(encoding="utf-8"), Path(env["HERMES_GRADLE_ROOT"]))


def test_crlf_wrapper_properties_are_supported() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        repo, env, log, _archive = make_repo(base, properties_newline="\r\n")
        result = run_gradle(repo, env)
        assert result.returncode == 0, result.stderr
        assert_common_arguments(log.read_text(encoding="utf-8"), Path(env["HERMES_GRADLE_ROOT"]))


def test_checksum_mismatch_fails_closed() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        repo, env, _log, _archive = make_repo(base)
        properties = repo / "gradle/wrapper/gradle-wrapper.properties"
        text = properties.read_text(encoding="utf-8")
        text = "\n".join(
            "distributionSha256Sum=" + ("0" * 64)
            if line.startswith("distributionSha256Sum=") else line
            for line in text.splitlines()
        ) + "\n"
        properties.write_text(text, encoding="utf-8")
        result = run_gradle(repo, env)
        assert result.returncode == 2
        assert "checksum mismatch" in result.stderr, result.stderr


def test_missing_checksum_warns_but_runs() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        repo, env, log, _archive = make_repo(base, checksum=False)
        result = run_gradle(repo, env)
        assert result.returncode == 0, result.stderr
        assert "distributionSha256Sum is not set" in result.stderr
        assert_common_arguments(log.read_text(encoding="utf-8"), Path(env["HERMES_GRADLE_ROOT"]))


def test_blocked_session_rejects_direct_gradle_before_execution() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        repo, env, log, _archive = make_repo(base)
        env.update({
            "HERMES_KANBAN_TASK": "t_guard",
            "HERMES_SESSION_ID": "session_guard",
        })
        guard_root = Path(env["HERMES_GRADLE_ROOT"]) / "session-blocks"
        guard_root.mkdir(parents=True)
        (guard_root / "t_guard--session_guard.blocked").write_text("GRADLE_STATUS=BLOCKED\n", encoding="utf-8")
        result = run_gradle(repo, env)
        assert result.returncode == 2, result.stderr
        assert "direct Gradle execution is blocked" in result.stderr, result.stderr
        assert not log.exists(), "managed Gradle must not start when the session guard is active"


def test_bounded_helper_bypasses_session_guard() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        repo, env, log, _archive = make_repo(base)
        env.update({
            "HERMES_KANBAN_TASK": "t_guard",
            "HERMES_SESSION_ID": "session_guard",
            "HERMES_GRADLE_BOUNDED_HELPER": "1",
        })
        guard_root = Path(env["HERMES_GRADLE_ROOT"]) / "session-blocks"
        guard_root.mkdir(parents=True)
        (guard_root / "t_guard--session_guard.blocked").write_text("GRADLE_STATUS=BLOCKED\n", encoding="utf-8")
        result = run_gradle(repo, env)
        assert result.returncode == 0, result.stderr
        assert_common_arguments(log.read_text(encoding="utf-8"), Path(env["HERMES_GRADLE_ROOT"]))


def main() -> int:
    tests = (
        test_linked_worktree_uses_primary_toolchain_without_local_metadata,
        test_non_git_project_uses_nearest_hermes_toolchain,
        test_cache_miss_downloads_and_runs_exact_distribution,
        test_project_cache_is_stable_per_workspace_and_respects_override,
        test_cache_hit_runs_without_source_archive,
        test_crlf_wrapper_properties_are_supported,
        test_checksum_mismatch_fails_closed,
        test_missing_checksum_warns_but_runs,
        test_blocked_session_rejects_direct_gradle_before_execution,
        test_bounded_helper_bypasses_session_guard,
    )
    for test in tests:
        test()
        print(f"[PASS] {test.__name__}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
