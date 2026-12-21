"""Offline coverage of privacy, session boundaries and the optional paired trial."""
import base64
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

import collect_metrics as m


SKILL = "dev-project-pattern"
POLICY = "dev-session-policy"
PRIVATE = "private-example"
KNOWN = {SKILL: "workflow", POLICY: "workflow"}


def view(name=SKILL, path=None):
    return {"function": {"name": "skill_view", "arguments": json.dumps({"name": name, "file_path": path})}}


def prompt(root):
    def item(folder, name):
        return {"path": str(folder / "workflow" / name / "SKILL.md"), "name": name,
                "skill_md_bytes": 9000, "index_line_bytes": 80}
    return {"system_prompt": {"bytes": 16000}, "skills_index": {"bytes": 900},
            "tools": {"json_bytes": 500, "count": 4},
            "skills_breakdown": [item(root, POLICY), item(root, SKILL),
                                 item(root.parent, "dev-" + PRIVATE), item(root, PRIVATE)]}


def stream(skill=True):
    events = [{"type": "tool_use", "name": "skill_view", "input": {"name": SKILL}, "tool_call_id": "a"},
              {"type": "tool_result", "name": "skill_view", "is_error": False, "duration_ms": 15,
               "tool_call_id": "a", "output": json.dumps({"success": True, "name": SKILL, "content": PRIVATE})}]
    done = {"type": "result", "duration_ms": 2000, "exit_code": 0, "text": PRIVATE,
            "tokens": {"input": 20 if skill else 9, "output": 1, "total": 21 if skill else 10,
                       "cache_read": 3, "cache_write": 2}}
    return (events if skill else []) + [done]


def jsonl(events):
    return "\n".join(map(json.dumps, events))


class HistoryTests(unittest.TestCase):
    def test_repeats_are_scoped_to_session_skill_and_file(self):
        calls = [view("workflow:" + SKILL), view("workflow/" + SKILL, "./SKILL.md"), view(POLICY),
                 view(path="references/a.md"), view(path="./references/a.md"), view(path="references/b.md"),
                 view(PRIVATE), view("plugin:" + SKILL), {"function": {"name": "terminal", "arguments": {
                     "command": "python scripts/detect_capabilities.py --repo " + PRIVATE}}}]
        data = m.summarize_calls([{"session_id": PRIVATE, "tool_calls": json.dumps(calls)},
                                  {"session_id": "b", "tool_calls": [view(), view(path="references/a.md")]}],
                                 KNOWN)
        self.assertEqual(data["skill_calls"], 10)
        self.assertEqual(data["body_reads"], 4)
        self.assertEqual(data["detector_commands"], 1)
        self.assertEqual(data["by_skill"][SKILL], {"sessions": 2, "body_reads": 3, "body_repeats": 1,
                                                  "reference_reads": 4, "reference_repeats": 1})
        self.assertNotIn(PRIVATE, json.dumps(data))
        self.assertNotIn("references", json.dumps(data))

    def test_unrecognized_rows_are_counted(self):
        data = m.summarize_calls([{"session_id": "a", "tool_calls": "{"}, {"tool_calls": [view()]},
                                  {"session_id": "b", "tool_calls": [view(None), view(path=1)]}], KNOWN)
        self.assertEqual((data["unreadable_rows"], data["unclassified_skills"]), (2, 2))
        self.assertEqual(data["body_reads"], 0)

    def test_reconcile_by_session_and_category(self):
        def row(**extra):
            return {**dict.fromkeys(m.TOKEN_KEYS, None), **extra}
        db = Mock()
        db.insight_sessions.return_value = [row(id="a", input_tokens=30, output_tokens=4),
                                            row(id="b", input_tokens=5, cache_write_tokens=3)]
        db.insight_model_usage.return_value = [
            row(session_id="a", input_tokens=19, output_tokens=1, cache_read_tokens=40),
            row(session_id="a", input_tokens=12, output_tokens=2)]
        db.insight_message_stats.return_value = {"user_messages": 3}
        db.insight_tool_call_payloads.return_value = []
        data = m.usage(db, 123, set())
        self.assertEqual([data[k] for k in m.TOKEN_KEYS], [36, 4, 40, 3])
        self.assertEqual(data["total_tokens"], 83)
        for invocation in db.mock_calls:
            self.assertEqual(invocation.kwargs, {"started_since": 123, "source": "cli"})
        db.insight_sessions.return_value = db.insight_model_usage.return_value = []
        self.assertEqual(m.usage(db, 123, set())["total_tokens"], 0)


class CollectorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / PRIVATE
        for name in (SKILL, POLICY):
            path = self.root / "workflow" / name / "SKILL.md"
            path.parent.mkdir(parents=True)
            path.touch()
        self.enter_patch(patch.dict(os.environ, HERMES_CONTAINER_CUSTOM_SKILLS_PATH=str(self.root)))
        self.cli = self.enter_patch(patch.object(m, "cli", side_effect=[
            "Hermes Agent v1.0.8 " + PRIVATE, json.dumps(prompt(self.root))]))
        self.history = self.enter_patch(patch.object(m, "read_history", return_value={
            **m.summarize_calls([], set()), "sessions": 4}))
        self.args = SimpleNamespace(days=7, benchmark=False, skill=SKILL, repeat=1)

    def enter_patch(self, context):
        self.addCleanup(context.stop)
        return context.start()

    def test_offline_default_and_same_window_comparison(self):
        previous = {"days": 7, "prompt": {"policy_bytes": 17000}, "usage": {"sessions": 2}}
        result = m.collect(self.args, previous)
        self.assertEqual(self.cli.call_args_list, [call("--version"), call("prompt-size", "--json")])
        self.assertEqual(self.history.call_args.args[1], KNOWN)
        self.assertEqual(result["metrics"]["status"], "ok")
        self.assertEqual(result["metrics"]["prompt"]["devkit_index_bytes"], 160)
        self.assertIn("-8000", result["comparison"])
        self.assertIn("| 2 | 4 | +2 |", result["comparison"])
        self.assertIn("스킬 4개", result["summary"])
        self.assertNotIn(PRIVATE, json.dumps(result))
        self.assertIsNone(result["benchmark"])
        self.assertEqual(len(result["history_header"].split(",")), len(result["history_row"].split(",")))
        previous["days"] = 14
        changed = m.report(result["metrics"], previous, None)
        self.assertNotIn("세션 수", changed["comparison"])
        self.assertIn("-8000", changed["comparison"])

    def test_bad_source_does_not_leak_or_fabricate_zero(self):
        self.cli.side_effect = [FileNotFoundError(PRIVATE), "invalid " + PRIVATE]
        self.history.side_effect = RuntimeError(PRIVATE)
        result = m.collect(self.args, {})
        self.assertEqual(result["metrics"]["status"], "partial")
        self.assertNotIn(PRIVATE, json.dumps(result))
        self.assertIn("미수집", result["summary"])
        self.assertNotIn("usage", result["metrics"])

    def test_unknown_skill_never_starts_model(self):
        self.args.benchmark, self.args.skill = True, PRIVATE
        result = m.collect(self.args, {})
        self.assertEqual(result["metrics"]["missing"], ["모델 실험"])
        self.assertEqual(self.cli.call_count, 2)

    def test_reject_corrupt_or_partial_baseline(self):
        def encode(obj):
            return base64.b64encode(json.dumps(obj).encode())
        data = {"status": "ok", "schema": 1, "prompt": {}, "usage": {}}
        self.assertEqual(m.previous_report(encode(data)), data)
        for raw in ("bad!", encode(None), encode(dict(data, prompt=[])), encode(dict(data, status="partial"))):
            self.assertEqual(m.previous_report(raw), {})


class BenchmarkTests(unittest.TestCase):
    def test_capped_output_must_still_match_the_requested_skill(self):
        events = stream()
        for target in (SKILL, POLICY):
            body = json.dumps({"success": True, "name": target, "content": "a" * 6000})
            events[1]["output"] = body[:5000] + "..."
            if target == SKILL:
                self.assertEqual(m.trial(jsonl(events), SKILL)["skill_ms"], 15)
            else:
                with self.assertRaises(ValueError):
                    m.trial(jsonl(events), SKILL)

    def test_paired_trials_use_separate_source_and_alternate_order(self):
        a, b = jsonl(stream(False)), jsonl(stream())
        with patch.object(m, "cli", side_effect=[a, b, b, a]) as run:
            result = m.benchmark(SKILL, 2)
        for invocation in run.call_args_list:
            args = invocation.args
            self.assertEqual(args[args.index("--source") + 1], "tool")
            self.assertEqual(args[args.index("--toolsets") + 1], "skills")
        self.assertEqual(result["median_input_delta"], 11)
        self.assertEqual(result["median_skill_ms"], 15)
        self.assertEqual(result["pairs"][0]["skill"]["elapsed_ms"], 2000)
        self.assertNotIn(PRIVATE, json.dumps(result))

    def test_reject_failed_incomplete_and_unrelated_trials(self):
        for index, change in [(0, {"input": {"name": POLICY}}), (1, {"tool_call_id": "b"}),
                              (1, {"is_error": True}), (1, {"output": {"success": False}}),
                              (2, {"replay_gap": True}), (2, {"exit_code": 1}), (1, {"duration_ms": -1})]:
            events = stream()
            events[index].update(change)
            with self.assertRaises(ValueError):
                m.trial(jsonl(events), SKILL)
        for events, target in [(stream(), None), (stream(False), SKILL), ([], None),
                               (stream() * 2, SKILL), (stream()[:-1], SKILL)]:
            with self.assertRaises(ValueError):
                m.trial(jsonl(events), target)


if __name__ == "__main__":
    unittest.main()
