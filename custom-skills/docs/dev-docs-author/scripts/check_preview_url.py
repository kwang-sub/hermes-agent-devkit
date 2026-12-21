"""Check a DevKit mock-review 1.2.0 result on stdin. Print only the verified URL."""
import argparse
from contextlib import closing
from html.parser import HTMLParser
from http.client import HTTPConnection, HTTPException
import json
from pathlib import Path
import re
import sys


HOST, PORT = "127.0.0.1", 8790
LIMIT = 4 * 1024 * 1024


class InvalidPreview(Exception):
    pass


def require(ok, message):
    if not ok:
        raise InvalidPreview(message)


def check_text(text):
    require(not re.search(r"\{\{\s*[\w.-]+\s*\}\}", text), "Unresolved template placeholder")


def get(path, mime="application/json"):
    # A fixed direct connection ignores proxy variables and never follows redirects.
    with closing(HTTPConnection(HOST, PORT, timeout=3)) as conn:
        conn.request("GET", path)
        with conn.getresponse() as response:
            if mime is None:
                require(response.status == 301 and response.getheader("Location") == path + "/",
                        "Unexpected board redirect")
                return
            require(response.status == 200 and response.headers.get_content_type() == mime,
                    "Missing or invalid board resource")
            data = response.read(LIMIT + 1)
            require(len(data) <= LIMIT and data.strip(), "Empty or oversized board resource")
            return json.loads(data) if mime == "application/json" else data


class Content(HTMLParser):
    """Check for actual markup with readable text, without fetching or running it."""
    markup = text = False
    code_depth = 0

    def handle_starttag(self, tag, attrs):
        self.markup = True
        if tag in ("pre", "code"):
            self.code_depth += 1
        for _, value in attrs:
            check_text(value or "")

    def handle_endtag(self, tag):
        if tag in ("pre", "code"):
            self.code_depth = max(0, self.code_depth - 1)

    def handle_data(self, data):
        # A technical article can intentionally teach template syntax in a code example.
        if not self.code_depth:
            check_text(data)
        if self.lasttag not in ("style", "script") and data.strip():
            self.text = True


def choices(doc, count):
    # The plugin fills defaults. Compare the ordered decision/option IDs and
    # original HTML/CSS, not the bytes of the normalized JSON file.
    check_text(json.dumps({k: v for k, v in doc.items() if k != "blocks"}, ensure_ascii=False))
    result = []
    for block in doc["blocks"]:
        if block["type"] != "decision":
            continue
        check_text(block.get("title", ""))
        options = block["options"]
        require(isinstance(options, list) and len(options) == count, "Wrong option count")
        content = []
        for index, option in enumerate(options):
            check_text(option.get("label", ""))
            html = option["html"]
            parser = Content()
            parser.feed(html)
            parser.close()
            require(parser.markup and parser.text, "Missing preview HTML")
            content.append((option.get("id") or "abcdef"[index], html))
        result.append((block["id"], content))
    require(result, "Missing decision")
    return doc.get("extra_css", ""), result


def check(native, source, count):
    rid, number, url = native["review_id"], native["round"], native["url"]
    require(native["mode"] == "local" and re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?", rid)
            and type(number) is int and number > 0 and url == f"http://{HOST}:{PORT}/r/{rid}",
            "Expected the native local review URL and round")
    expected = choices(source, count)
    health = get("/healthz")
    require(health["ok"] is True and health["service"] == "mock-review", "Wrong local service")
    path = f"/r/{rid}"
    get(path, None)
    board = get(path + "/", "text/html")
    require(b'src="board.js"' in board and b'href="board.css"' in board and b'id="app"' in board,
            "Missing review board")
    # The HTML alone is just a loading screen.
    get(path + "/board.js", "text/javascript")
    get(path + "/board.css", "text/css")
    state = get(path + "/state.json")
    require(state["id"] == rid and state["mode"] == "local" and state["status"] == "open"
            and type(state["current_round"]) is int and state["current_round"] == number,
            "Wrong review, status or round")
    current, = (r for r in state["rounds"] if type(r["n"]) is int and r["n"] == number)
    variant, = current["variants"]
    relative = f"rounds/{number}/a/decisions.json"
    require(current["kind"] == "decisions" and variant["id"] == "a" and variant["file"] == relative,
            "Wrong decision path")
    require(choices(get(path + "/" + relative), count) == expected, "Unexpected preview content")
    return url


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--options", required=True, type=int, choices=range(1, 7),
                        help="expected number of options per decision")
    parser.add_argument("--decisions", required=True, type=Path, help="original decisions.json")
    args = parser.parse_args()
    try:
        source = json.loads(args.decisions.read_text(encoding="utf-8"))
        print(check(json.load(sys.stdin), source, args.options))
        return 0
    except InvalidPreview as exc:
        message = str(exc)
    except (OSError, HTTPException):
        message = "Cannot read the source or reach the local review server"
    except (KeyError, TypeError, ValueError, RecursionError):
        message = "Invalid review data"
    # Raw state, response bodies and exception details may contain tokens.
    print(message, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
