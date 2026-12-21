"""Check a Book Club body fragment and extract code as data. Never execute it."""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


TAGS = set("div span h2 h3 h4 p a b i strong em del u s pre code kbd blockquote "
           "details summary ol ul li table caption thead tbody tfoot tr th td br hr img sup sub".split())
ATTRS = set("id class title alt src href type start colspan rowspan scope width height".split())
PARENTS = {"bc-note": None, "bc-grid": "bc-note", "bc-index": "bc-grid",
           "bc-text": "bc-grid", "toc": "bc-index"}


# Keep framework names intact and allow Korean particles after an identifier.
TERM = re.compile(r"[A-Za-z][A-Za-z0-9_]*(?:[.-][A-Za-z0-9_]+)*(?:\+\+|#)?")


def shares_keyword(label, heading):
    terms = set(TERM.findall(label.casefold()))
    if terms:
        return bool(terms.intersection(TERM.findall(heading.casefold())))
    words = re.findall(r"[가-힣]{2,}", label)
    return not words or any(word in heading for word in words)


class Article(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.warnings = []
        self.labels = []
        self.titles = []
        # Keep punctuation in code and link labels out of sentence counts.
        self.prose = []
        self.paragraphs = 0
        self.long_count = 0
        self.capture = None
        self.last_callout = False
        self.ending = None
        self.repeat = 0
        self.summary_seen = None
        self.parts = set()
        self.ids = set()
        self.targets = []
        self.headings = []
        self.blocks = []
        self.numbers = {"span": [], "b": []}
        self.pre_count = 0
        self.number = None
        self.block = None

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if tag not in TAGS or len(props) != len(attrs) or not props.keys() <= ATTRS:
            raise ValueError(f"Unexpected tag or attributes at {self.getpos()}")
        for name, value in attrs:
            if value is None:
                raise ValueError(f"Missing {name} value")
            if name in {"href", "src"} and urlsplit(value.strip()).scheme not in {"", "http", "https"}:
                raise ValueError(f"Unsupported URL at {self.getpos()}")
        if "id" in props:
            if props["id"] in self.ids:
                raise ValueError("Duplicate id")
            self.ids.add(props["id"])
        classes = set(props.get("class", "").split())
        parent, scope = self.stack[-1] if self.stack else (None, set())
        if not self.stack and "bc-note" not in classes:
            raise ValueError("Expected bc-note root")
        for part in classes.intersection(PARENTS):
            expected = PARENTS[part]
            misplaced = expected not in scope if expected else bool(self.stack)
            if part in self.parts or misplaced:
                raise ValueError(f"Misplaced or repeated {part}")
            self.parts.add(part)
        if tag == "details":
            if "bc-text" not in scope or self.summary_seen is not None:
                raise ValueError("Expected details directly inside bc-text")
            self.summary_seen = False
        if tag == "summary":
            if parent != "details" or self.summary_seen is not False:
                raise ValueError("Unexpected summary")
            self.summary_seen = True
        elif parent == "details" and not self.summary_seen:
            raise ValueError("Expected summary first")
        if "bc-text" in scope:
            callout = "bc-callout" in classes
            if callout and self.last_callout:
                self.warn("연속 강조 영역")
            self.last_callout = callout
            if tag != "p":
                self.ending = None
            else:
                self.prose = []
                self.capture = (tag, self.getpos()[0], [])
        if self.capture and self.capture[0] == "p" and tag in {"a", "code", "br"}:
            if not any(t in {"a", "code"} for t, _ in self.stack):
                self.prose.append({"a": "\uFFFC", "code": "X", "br": " "}[tag])
        if tag == "h2":
            if "bc-text" not in scope:
                raise ValueError("Heading outside bc-text")
            self.headings.append(props.get("id"))
            self.capture = (tag, self.getpos()[0], [])
        if tag == "a" and "toc" in scope:
            self.capture = (tag, self.getpos()[0], [])
            self.targets.append(props.get("href"))
        if (parent == "h2" and tag == "span") or (parent == "a" and tag == "b" and self.in_toc()):
            self.number = []
        if self.block is not None and tag != "span":
            raise ValueError("Escape markup inside code blocks")
        if tag == "pre":
            self.pre_count += 1
            if "bc-example" not in scope:
                raise ValueError("Missing bc-example")
        if parent == "pre":
            if tag != "code":
                raise ValueError("Expected pre > code")
            self.block = []
        if tag not in {"img", "br", "hr"}:
            self.stack.append((tag, classes))

    def in_toc(self):
        return any("toc" in classes for _, classes in self.stack)

    def warn(self, message, line=None):
        self.warnings.append(f"{line or self.getpos()[0]}행: {message}")

    def review_text(self):
        tag, line, chunks = self.capture
        self.capture = None
        text = " ".join("".join(chunks).split())
        if tag == "h2":
            if not text:
                raise ValueError("Missing heading title")
            self.titles.append((text, line))
            return
        if tag == "a":
            if not text:
                raise ValueError("Missing TOC label")
            if len(text) > 14:
                self.warn("목차 14자 초과", line)
            if text in self.labels:
                self.warn("목차 중복", line)
            self.labels.append(text)
            return
        self.paragraphs += 1
        prose = "".join(self.prose).strip()
        # A standalone citation can also interrupt a paragraph. A Korean
        # particle directly following the link keeps it in the sentence.
        if re.search(r"[.!?。]\s*\uFFFC(?=\s|$|[·,|/]\s*\uFFFC)", prose):
            self.warn("문장 뒤 참고 링크를 bc-reference로 분리", line)
        if len(re.findall(r"[.!?。]+(?=\s|$)", prose)) >= 3:
            self.warn("한 문단에 세 문장 이상", line)
        if len(text) > 120:
            self.long_count += 1
            self.warn("문단 120자 초과", line)
        match = re.search(r"(합니다|입니다|습니다|니다|네요|죠|이다|한다)[.!?。]?$", text)
        ending = match.group(1) if match else None
        self.repeat = self.repeat + 1 if ending and ending == self.ending else 1
        self.ending = ending
        if self.repeat == 3:
            self.warn("세 문단의 종결어미 반복", line)

    def handle_data(self, data):
        if self.capture and self.number is None:
            self.capture[2].append(data)
            if self.capture[0] == "p" and not any(t in {"a", "code"} for t, _ in self.stack):
                self.prose.append(data)
        if self.block is not None:
            self.block.append(data)
        if self.number is not None:
            self.number.append(data)
        if data.strip() and (not self.stack or self.stack[-1][0] == "pre"):
            raise ValueError("Unexpected text outside body or code")

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop()[0] != tag:
            raise ValueError(f"Unbalanced {tag}")
        if tag == "details":
            if not self.summary_seen:
                raise ValueError("Missing summary")
            self.summary_seen = None
        if self.capture and tag == self.capture[0]:
            self.review_text()
        if tag == "code" and self.block is not None:
            self.blocks.append("".join(self.block))
            self.block = None
        if tag in {"span", "b"} and self.number is not None:
            self.numbers[tag].append("".join(self.number).strip())
            self.number = None

    def handle_decl(self, decl):
        raise ValueError("Expected fragment, not a document")


def extract(fragment, warnings=None):
    parser = Article()
    parser.feed(fragment)
    parser.close()
    if parser.stack or parser.parts != PARENTS.keys() or not parser.headings:
        raise ValueError("Incomplete Book Club layout")
    numbers = [f"{n:02}" for n in range(1, len(parser.headings) + 1)]
    ids = ["bc-part" + n for n in numbers]
    if parser.headings != ids or parser.targets != ["#" + name for name in ids]:
        raise ValueError("Check TOC links and heading ids")
    if parser.pre_count != len(parser.blocks):
        raise ValueError("Expected one code block per pre")
    if any(group != numbers for group in parser.numbers.values()):
        raise ValueError("Check TOC and heading numbers")
    if parser.long_count * 10 > parser.paragraphs:
        parser.warnings.append(f"120자 초과 문단 비율 10% 초과 ({parser.long_count}/{parser.paragraphs})")
    for label, (heading, line) in zip(parser.labels, parser.titles):
        if not shares_keyword(label, heading):
            parser.warn(f"목차 '{label}'와 소제목의 공통 핵심어 확인", line)
    if warnings is not None:
        warnings.extend(parser.warnings)
    return parser.blocks


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("html", type=Path)
    cli.add_argument("--expected", type=Path, help="JSON string array of reviewed code blocks")
    cli.add_argument("--review", action="store_true", help="Return 1 for editorial review warnings")
    args = cli.parse_args()
    try:
        warnings = []
        blocks = extract(args.html.read_text(encoding="utf-8"), warnings)
        for warning in warnings:
            print(f"경고 {warning}", file=sys.stderr)
        if args.expected and json.loads(args.expected.read_text(encoding="utf-8")) != blocks:
            raise ValueError("Published code differs from reviewed blocks")
    except (ValueError, OSError) as error:
        cli.error(str(error))
    print(json.dumps(blocks, ensure_ascii=False))
    if args.review and warnings:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
