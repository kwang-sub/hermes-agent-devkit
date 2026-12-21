"""Check a Book Club body fragment and extract code as data. Never execute it."""
import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


TAGS = set("div span h2 h3 h4 p a b i strong em del u s pre code kbd blockquote "
           "ol ul li table caption thead tbody tfoot tr th td br hr img sup sub".split())
ATTRS = set("id class title alt src href type start colspan rowspan scope width height".split())
PARENTS = {"bc-note": None, "bc-grid": "bc-note", "bc-index": "bc-grid",
           "bc-text": "bc-grid", "toc": "bc-index"}


class Article(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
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
        if tag == "h2":
            if "bc-text" not in scope:
                raise ValueError("Heading outside bc-text")
            self.headings.append(props.get("id"))
        if tag == "a" and "toc" in scope:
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

    def handle_data(self, data):
        if self.block is not None:
            self.block.append(data)
        if self.number is not None:
            self.number.append(data)
        if data.strip() and (not self.stack or self.stack[-1][0] == "pre"):
            raise ValueError("Unexpected text outside body or code")

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop()[0] != tag:
            raise ValueError(f"Unbalanced {tag}")
        if tag == "code" and self.block is not None:
            self.blocks.append("".join(self.block))
            self.block = None
        if tag in {"span", "b"} and self.number is not None:
            self.numbers[tag].append("".join(self.number).strip())
            self.number = None

    def handle_decl(self, decl):
        raise ValueError("Expected fragment, not a document")


def extract(fragment):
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
    return parser.blocks


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("html", type=Path)
    cli.add_argument("--expected", type=Path, help="JSON string array of reviewed code blocks")
    args = cli.parse_args()
    try:
        blocks = extract(args.html.read_text(encoding="utf-8"))
        if args.expected and json.loads(args.expected.read_text(encoding="utf-8")) != blocks:
            raise ValueError("Published code differs from reviewed blocks")
    except (ValueError, OSError) as error:
        cli.error(str(error))
    print(json.dumps(blocks, ensure_ascii=False))


if __name__ == "__main__":
    main()
