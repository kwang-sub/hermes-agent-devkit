"""One-shot collector for Hermes CLI. Only aggregate, allowlisted fields leave the container."""
import argparse
import base64
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
from statistics import median
import subprocess
import sys

TOKEN_KEYS = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens")
SKILL_NAME = re.compile(r"dev-[a-z0-9]+(?:-[a-z0-9]+)+")
# Only these numeric fields and a timestamp are copied to the historical CSV.
FIELDS = {
    "system_bytes": "시스템 프롬프트(B)",
    "index_bytes": "스킬 색인(B)",
    "devkit_index_bytes": "DevKit 스킬 색인(B)",
    "policy_bytes": "세션 정책 파일(B)",
    "tool_bytes": "도구 스키마(B)",
    "sessions": "세션 수",
    "user_messages": "사용자 메시지 수",
    "input_tokens": "입력 토큰",
    "output_tokens": "출력 토큰",
    "cache_read_tokens": "캐시 읽기",
    "cache_write_tokens": "캐시 쓰기",
    "total_tokens": "캐시 포함 전체 토큰",
    "skill_calls": "전체 스킬 조회 요청",
    "body_reads": "DevKit 본문 조회",
    "body_repeats": "DevKit 본문 반복",
    "reference_reads": "DevKit 참조 조회",
    "reference_repeats": "DevKit 참조 반복",
    "detector_commands": "탐지기 명령이 포함된 터미널 요청",
}


def cli(*args, timeout=90):
    return subprocess.run(
        ["hermes", *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, check=True, timeout=timeout, encoding="utf-8",
    ).stdout


def count(value):
    if type(value) is not int or value < 0:
        raise ValueError("invalid counter")
    return value


def summarize_prompt(data, root):
    # Do not export names or paths of personal skills or custom tool sets.
    catalog = {}
    for row in data["skills_breakdown"]:
        path = Path(row.get("path") or "")
        name = row["name"]
        if (SKILL_NAME.fullmatch(name) and path.is_relative_to(root) and ".." not in path.parts
                and path.parent.name == name and path.name == "SKILL.md"):
            catalog[name] = {"file_bytes": count(row["skill_md_bytes"]),
                             "index_bytes": count(row["index_line_bytes"])}
    return {
        "system_bytes": count(data["system_prompt"]["bytes"]),
        "index_bytes": count(data["skills_index"]["bytes"]),
        "tool_bytes": count(data["tools"]["json_bytes"]),
        "tool_count": count(data["tools"]["count"]),
        "skill_count": len(data["skills_breakdown"]),
        "devkit_count": len(catalog),
        "devkit_index_bytes": sum(x["index_bytes"] for x in catalog.values()),
        "policy_bytes": catalog.get("dev-session-policy", {}).get("file_bytes"),
        "skills": catalog,
    }


def decode(raw, kind):
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            return None
    return raw if isinstance(raw, kind) else None


def summarize_calls(rows, known):
    """Count attempts, distinguishing repeat reads of the same file within one session."""
    overall = Counter(dict.fromkeys(("skill_calls", "body_reads", "body_repeats",
                                    "reference_reads", "reference_repeats", "detector_commands",
                                    "unclassified_skills", "unreadable_rows"), 0))
    by_skill = defaultdict(Counter)
    seen, sessions = set(), set()
    for row in rows:
        sid = row.get("session_id")
        calls = decode(row.get("tool_calls"), list)
        if not sid or calls is None:
            overall["unreadable_rows"] += 1
            continue
        for call in calls:
            fn = call.get("function") if isinstance(call, dict) else None
            if not isinstance(fn, dict):
                overall["unreadable_rows"] += 1
                continue
            args = decode(fn.get("arguments"), dict) or {}
            if fn.get("name") == "terminal" and "detect_capabilities.py" in str(args.get("command", "")):
                overall["detector_commands"] += 1
            if fn.get("name") != "skill_view":
                continue
            overall["skill_calls"] += 1
            name, path = args.get("name"), args.get("file_path")
            if not isinstance(name, str) or not name.strip() or not isinstance(path, (str, type(None))):
                overall["unclassified_skills"] += 1
                continue
            category, _, name = name.strip().rstrip("/").replace(":", "/").rpartition("/")
            if name not in known or (category and known[name] != category):
                continue
            file = str(Path(path or "SKILL.md"))
            part = "body" if file == "SKILL.md" else "reference"
            key = (sid, name, file)
            if (sid, name) not in sessions:
                by_skill[name]["sessions"] += 1
                sessions.add((sid, name))
            for counter in (by_skill[name], overall):
                counter[part + "_reads"] += 1
                if key in seen:
                    counter[part + "_repeats"] += 1
            seen.add(key)
    return {**overall, "by_skill": dict(by_skill)}


def usage(analytics, since, known):
    window = {"started_since": since, "source": "cli"}
    sessions = analytics.insight_sessions(**window)
    # Mirror Insights: reconcile model rows (including auxiliary uses) per session and
    # token category. Do not add the same usage twice or export provider identifiers.
    totals = defaultdict(Counter)
    for row in analytics.insight_model_usage(**window):
        for key in TOKEN_KEYS:
            totals[row["session_id"]][key] += count(row[key] if row[key] is not None else 0)
    for row in sessions:
        current = totals[row["id"]]
        for key in TOKEN_KEYS:
            current[key] = max(current[key], count(row[key] if row[key] is not None else 0))
    tokens = {k: sum(t[k] for t in totals.values()) for k in TOKEN_KEYS}
    calls = summarize_calls(analytics.insight_tool_call_payloads(**window), known)
    return {"sessions": len(sessions), "user_messages": count(analytics.insight_message_stats(**window)["user_messages"] or 0),
            **tokens, "total_tokens": sum(tokens.values()), **calls}


def read_history(since, known):
    # The reader never migrates or repairs the session store.
    from hermes_constants import get_hermes_home
    from persistence_assembly import open_persistence_reader
    with open_persistence_reader(Path(get_hermes_home())) as reader:
        return usage(reader.usage_analytics, since, known)


def trial(raw, skill):
    events = [json.loads(line) for line in raw.splitlines() if line.strip()]
    if not events or sum(e["type"] == "result" for e in events) != 1:
        raise ValueError("missing or ambiguous result")
    done = events[-1]
    if done["type"] != "result" or done["exit_code"] != 0 or done.get("replay_gap") or done.get("error"):
        raise ValueError("incomplete run")
    tools = [e for e in events if e["type"] in ("tool_use", "tool_result")]
    if len(tools) != (2 if skill else 0):
        raise ValueError("unexpected number of tool events")
    result = {"elapsed_ms": count(done["duration_ms"])}
    if skill:
        start, end = tools
        args = start["input"]
        if (start["type"] != "tool_use" or end["type"] != "tool_result"
                or start["name"] != "skill_view" or end["name"] != "skill_view"
                or args.get("name") != skill or args.get("file_path")
                or not start.get("tool_call_id") or start["tool_call_id"] != end.get("tool_call_id")
                or end["is_error"] is not False):
            raise ValueError("invalid skill sample")
        output = end.get("output")
        payload = decode(output, dict)
        # Hermes stream-json caps tool output at 5,000 characters, including only
        # the beginning of long skill bodies. Validate the success/name prefix.
        if isinstance(output, str) and len(output) == 5003 and output.endswith("..."):
            prefix = re.match(r'^\{\s*"success"\s*:\s*true\s*,\s*"name"\s*:\s*"([^"]+)"\s*,', output)
            if prefix:
                payload = {"success": True, "name": prefix[1]}
        if not payload or payload.get("success") is not True or payload.get("name") != skill:
            raise ValueError("skill read failed")
        result["skill_ms"] = count(end["duration_ms"])
    for key in ("input", "output", "total", "cache_read", "cache_write"):
        result[key] = count(done["tokens"][key])
    if not result["total"]:
        raise ValueError("missing usage")
    return result


def benchmark(skill, repeat):
    # Use fresh runs and alternate order. Exclude benchmark sessions from CLI history.
    samples = []
    for i in range(repeat):
        pair = {}
        for label in (("control", "skill") if i % 2 == 0 else ("skill", "control")):
            target = skill if label == "skill" else None
            query = (f"skill_view로 {target} 본문만 정확히 한 번 읽고 다른 도구 없이 완료라고만 답해주세요."
                     if target else "도구를 호출하지 말고 완료라고만 답해주세요.")
            raw = cli("chat", "--oneshot", "--format", "stream-json", "--source", "tool", "--toolsets", "skills",
                      "--run-budget", "90", "--max-turns", "3", "-q", query, timeout=120)
            pair[label] = trial(raw, target)
        samples.append(pair)
    return {"skill": skill, "pairs": samples,
            "median_skill_ms": median(p["skill"]["skill_ms"] for p in samples),
            "median_input_delta": median(p["skill"]["input"] - p["control"]["input"] for p in samples)}


def report(metrics, previous, bench):
    """Generate only numeric comparisons. A changed window is not a usage delta."""
    days = metrics["days"]
    values = {**(metrics.get("prompt") or {}), **(metrics.get("usage") or {})}
    before = {**(previous.get("prompt") or {}), **(previous.get("usage") or {})}
    lines = ["# Hermes DevKit 측정", "",
             f"최근 {days}일 이내 시작한 CLI 세션이 대상입니다. 측정 시각은 {metrics['utc']}입니다.", ""]
    if metrics.get("prompt"):
        lines += [f"스킬 {values['skill_count']}개 중 DevKit 스킬은 {values['devkit_count']}개입니다. "
                  "파일과 색인 크기는 바이트 단위입니다. 토큰 수는 세션 전체의 사용량입니다.", ""]
    if metrics["missing"]:
        lines += ["수집하지 못한 항목은 " + ", ".join(metrics["missing"]) + "입니다. 이전 정상 결과를 유지합니다.", ""]
    lines += ["| 측정 항목 | 값 |", "|---|---:|"]
    diff = ["# 직전 정상 측정과 비교", ""]
    if not previous:
        diff.append("비교 가능한 이전 정상 측정이 없습니다.")
    else:
        diff += ["양수는 증가, 음수는 감소입니다. 측정 기간이 다르면 사용량 비교를 생략합니다.",
                 "기본 프롬프트와 도구 구성은 같은 프로필과 작업 위치에서 비교하세요.", "",
                 "| 항목 | 이전 | 현재 | 변화 |", "|---|---:|---:|---:|"]
    for k, title in FIELDS.items():
        value, old = values.get(k), before.get(k)
        lines.append(f"| {title} | {value if value is not None else '미수집'} |")
        if (value is not None and type(old) is int and
                (k.endswith("_bytes") or previous.get("days") == days)):
            diff.append(f"| {title} | {old} | {value} | {value - old:+d} |")
    if values.get("by_skill"):
        lines += ["", "## DevKit 스킬 조회", "",
                  "| 스킬 | 세션 | 본문 | 본문 반복 | 참조 | 참조 반복 |", "|---|---:|---:|---:|---:|"]
        for name, row in sorted(values["by_skill"].items()):
            counts = (row.get(k, 0) for k in ("sessions", "body_reads", "body_repeats",
                                              "reference_reads", "reference_repeats"))
            lines.append(f"| {name} | " + " | ".join(map(str, counts)) + " |")
    lines += ["", "반복은 같은 세션에서 같은 파일을 두 번째부터 요청한 횟수입니다. "
              "실패와 필요한 재확인도 포함됩니다. 변경이 없으면 짧은 응답만 올 수 있습니다. "
              "자동 로딩과 일반 파일 읽기는 제외됩니다.",
              "탐지기 지표는 명령 문자열에서 확인한 요청 수이며 실제 실행 성공 횟수는 알 수 없습니다."]
    if bench:
        lines += ["", "## 별도 모델 실험", "",
                  f"{bench['skill']}의 조회 시간 중앙값은 {bench['median_skill_ms']}ms입니다.",
                  f"대조 요청 대비 입력 토큰 차이의 중앙값은 {bench['median_input_delta']}개입니다. "
                  "요청별 차이에는 질문과 모델 처리 차이도 포함됩니다."]
    columns = ["utc", "days", "status", *FIELDS]
    row = {**values, **metrics}
    return {"metrics": metrics, "summary": "\n".join(lines) + "\n",
            "comparison": "\n".join(diff) + "\n", "benchmark": bench,
            "history_header": ",".join(columns),
            "history_row": ",".join(str(row[k]) if row.get(k) is not None else "" for k in columns)}


def previous_report(encoded):
    if encoded:
        try:
            data = json.loads(base64.b64decode(encoded, validate=True))
            if (isinstance(data, dict) and data.get("schema") == 1 and data.get("status") == "ok"
                    and all(isinstance(data.get(key), dict) for key in ("prompt", "usage"))):
                return data
        except (ValueError, TypeError):
            pass
    return {}


def collect(args, previous):
    now = datetime.now(timezone.utc)
    missing = []
    data = {"schema": 1, "days": args.days, "source": "cli", "utc": now.isoformat(timespec="seconds"),
            "missing": missing}
    # Each source is independent. Errors can include paths and raw sessions. Do not export them.
    root = Path(os.environ.get("HERMES_CONTAINER_CUSTOM_SKILLS_PATH") or "/opt/custom-skills")
    known = {p.parent.name: p.parent.parent.name for p in root.glob("*/*/SKILL.md")
             if SKILL_NAME.fullmatch(p.parent.name)}
    try:
        version = re.search(r"Hermes Agent v(\d+\.\d+\.\d+)", cli("--version"))
        if version:
            data["hermes_version"] = version[1]
    except (OSError, subprocess.SubprocessError):
        pass
    if "hermes_version" not in data:
        missing.append("Hermes 버전")
    try:
        prompt = summarize_prompt(json.loads(cli("prompt-size", "--json")), root)
        data["prompt"] = prompt
        if not prompt["policy_bytes"]:
            missing.append("세션 정책")
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError):
        missing.append("프롬프트")
    if not known:
        missing.append("DevKit 스킬 목록")
    try:
        data["usage"] = read_history(now.timestamp() - args.days * 86400, known)
        if data["usage"]["unreadable_rows"] or data["usage"]["unclassified_skills"]:
            missing.append("일부 도구 호출")
    except Exception:
        missing.append("세션 통계")
    bench = None
    if args.benchmark:
        try:
            if args.skill not in known:
                raise ValueError("unknown skill")
            bench = benchmark(args.skill, args.repeat)
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, subprocess.SubprocessError):
            missing.append("모델 실험")
    data["status"] = "partial" if missing else "ok"
    return report(data, previous, bench)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--skill", default="dev-project-pattern")
    parser.add_argument("--repeat", type=int, default=5)
    args = parser.parse_args()
    if not 1 <= args.days <= 365 or not 1 <= args.repeat <= 20:
        parser.error("Invalid days or repeat count")
    sys.path.insert(0, "/opt/hermes")
    previous = previous_report(globals().get("PREVIOUS_B64", ""))
    with open(os.devnull, "w") as sink, redirect_stdout(sink):
        result = collect(args, previous)
    print(json.dumps(result, ensure_ascii=True, allow_nan=False))


if __name__ == "__main__":
    main()
