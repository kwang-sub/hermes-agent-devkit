"""Exercise the CLI against local mock-review responses without opening sockets."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from http.client import HTTPResponse
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_preview_url as preview


BOARD = '/r/doc-123'
URL = 'http://127.0.0.1:8790' + BOARD
SECRET = 'sensitive-test-value'


class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.prepare()

    def prepare(self, number=1, count=1):
        self.native = dict(review_id="doc-123", round=number, mode="local", url=URL)
        self.count = count
        options = [dict(id=i, html=f"<p>시안 {i}</p>") for i in "abcdef"[:count]]
        self.source = dict(blocks=[dict(type="decision", id="post", options=options)])
        self.remote = deepcopy(self.source)
        self.remote.update(extra_css="", preset="design")
        file = f"rounds/{number}/a/decisions.json"
        self.current = dict(n=number, kind="decisions", variants=[dict(id="a", file=file)])
        self.state = dict(id="doc-123", mode="local", status="open", token=SECRET,
                          current_round=number, rounds=[self.current])
        self.replies = {
            "/healthz": dict(ok=True, service="mock-review"),
            BOARD: BOARD + "/",
            BOARD + "/": '<div id="app"><link href="board.css"><script src="board.js"></script></div>',
            BOARD + "/board.js": "/* board */",
            BOARD + "/board.css": ".board {}",
            BOARD + "/state.json": self.state,
            BOARD + "/" + file: self.remote,
        }
        self.calls = []

    def connect(self, host, port, timeout):
        self.assertEqual((host, port), ("127.0.0.1", 8790))
        conn = Mock()
        conn.request.side_effect = lambda method, path: self.calls.append((method, path))
        conn.getresponse.side_effect = self.response
        return conn

    def response(self):
        method, path = self.calls[-1]
        self.assertEqual(method, "GET")
        value = self.replies[path]
        if isinstance(value, Exception):
            raise value
        if path == BOARD:
            raw = f"301 Moved\r\nLocation: {value}\r\n\r\n"
        elif path.endswith((".css", ".js")):
            mime = "text/css" if path.endswith(".css") else "text/javascript"
            raw = f"200 OK\r\nContent-Type: {mime}\r\n\r\n{value}"
        elif isinstance(value, str):
            raw = f"200 OK\r\nContent-Type: text/html; charset=utf-8\r\n\r\n{value}"
        else:
            raw = "200 OK\r\nContent-Type: application/json\r\n\r\n" + json.dumps(value)
        sock = Mock()
        sock.makefile.return_value = BytesIO(("HTTP/1.0 " + raw).encode())
        response = HTTPResponse(sock)
        response.begin()
        return response

    def run_cli(self, ok=False):
        args = ["check_preview_url.py", "--options", str(self.count), "--decisions", "source.json"]
        out, err = StringIO(), StringIO()
        with (patch.object(preview, "HTTPConnection", self.connect), patch.object(sys, "argv", args),
              patch.object(Path, "read_text", return_value=json.dumps(self.source)),
              patch.object(sys, "stdin", StringIO(json.dumps(self.native))),
              redirect_stdout(out), redirect_stderr(err)):
            self.assertEqual(preview.main(), 0 if ok else 1)
        self.assertEqual(out.getvalue(), URL + "\n" if ok else "")
        self.assertEqual(bool(err.getvalue()), not ok)
        self.assertNotIn(SECRET, err.getvalue())

    def test_single_then_multiple_options_at_same_url(self):
        self.native["server_up"] = False  # server recovered after create
        self.run_cli(ok=True)
        for count in (2, 6):
            self.prepare(2, count)
            self.state["rounds"].insert(0, dict(n=1))
            self.run_cli(ok=True)
            self.assertEqual(self.calls[-1], ("GET", BOARD + "/rounds/2/a/decisions.json"))

    def test_invalid_origin_or_id_never_connects(self):
        for bad in ("https://example.org", "http://127.0.0.1:9000" + BOARD, URL + "?key=" + SECRET,
                    URL + "/", URL + "#x", URL + "/../other", URL + "-other", "file:///tmp/post.html",
                    "http://user@127.0.0.1:8790" + BOARD, "http://localhost:8790" + BOARD, ""):
            self.native["url"] = bad
            self.run_cli()
        self.assertFalse(self.calls)
        for change in (dict(mode="herenow"), dict(round=True), dict(round=0), dict(review_id="other"),
                       dict(review_id="../other", url="http://127.0.0.1:8790/r/../other")):
            self.prepare()
            self.native.update(change)
            self.run_cli()
            self.assertFalse(self.calls)

    def test_no_redirect_to_other_host_or_review(self):
        for location in ("//example.org/" + SECRET, "/r/other/"):
            self.replies[BOARD] = location
            self.run_cli()
            self.assertEqual(self.calls[-1], ("GET", BOARD))

    def test_server_and_board_failures(self):
        for path, value in (("/healthz", ConnectionRefusedError(SECRET)), ("/healthz", dict(ok=True)),
                            (BOARD + "/board.js", ""), (BOARD + "/board.css", "  "),
                            (BOARD + "/", "<html>error</html>"), (BOARD + "/state.json", "not JSON")):
            self.prepare()
            self.replies[path] = value
            self.run_cli()

    def test_state_cannot_switch_review_or_round(self):
        for field, value in (("id", "other"), ("mode", "tailscale"), ("status", "closed"),
                             ("current_round", 2), ("rounds", [])):
            self.prepare()
            self.state[field] = value
            self.run_cli()
        self.prepare()
        self.current["variants"][0]["file"] = "../other/decisions.json"
        self.run_cli()
        self.assertEqual(self.calls[-1], ("GET", BOARD + "/state.json"))

    def test_html_required_for_every_option(self):
        for value in ("", "<p>&nbsp;</p>", "<!-- note -->", "<p>{{SUMMARY_TITLE}}</p>"):
            self.prepare(1, 2)
            self.remote["blocks"][0]["options"][1]["html"] = value
            self.source = self.remote
            self.run_cli()

    def test_content_matches_original_across_pages(self):
        self.prepare(1, 2)
        self.source["blocks"].append(dict(self.source["blocks"][0], id="steps"))
        self.remote["blocks"] = deepcopy(self.source["blocks"])
        self.run_cli(ok=True)
        page = self.remote["blocks"][-1]
        page["options"] = [dict(id="a", html="<p>다른 시안</p>"), page["options"][1]]
        self.run_cli()
        page["options"] = self.source["blocks"][-1]["options"]
        self.remote["extra_css"] = "p{color:red}"
        self.run_cli()
        self.remote["extra_css"] = ""
        page["id"] = "other"
        self.run_cli()

    def test_sample_code_is_not_an_unfilled_presentation_template(self):
        example = "<pre><code>{{user.name}}</code></pre><p>값은 <code>{{id}}</code>로 표시합니다.</p>"
        self.source["blocks"][0]["options"][0]["html"] = example
        self.remote.update(deepcopy(self.source))
        self.run_cli(ok=True)
        self.source["blocks"][0]["options"][0]["html"] += "<p>{{SUMMARY_TITLE}}</p>"
        self.remote.update(deepcopy(self.source))
        self.run_cli()

    def test_missing_or_wrong_choices_and_template(self):
        self.count = 2
        self.run_cli()
        self.source = json.loads((ROOT / "templates/pptx-html-decisions.json").read_text(encoding="utf-8"))
        self.run_cli()
        self.assertFalse(self.calls)
