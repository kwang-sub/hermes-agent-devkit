"""Check a Book Club body fragment and extract code as data. Never execute it."""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree.ElementTree import TreeBuilder


TAGS = set("div span h2 h3 h4 p a b i strong em del u s pre code kbd blockquote "
           "details summary ol ul li table caption thead tbody tfoot tr th td br hr img sup sub".split())
ATTRS = set("id class title alt src href type start colspan rowspan scope width height".split())
PARENTS = {"bc-note": None, "bc-grid": "bc-note", "bc-index": "bc-grid",
           "bc-text": "bc-grid", "toc": "bc-index"}


VOID = {"img", "br", "hr"}
TEXT_ROWS = {"p", "div", "span", "strong", "b", "i", "em"}
BLOCK_GROUPS = {"bc-sources", "bc-reference", "bc-example", "bc-callout", "wide"}


def text_of(node):
    return " ".join("".join(node.itertext()).split())


class Article(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.warnings = []
        self.labels = []
        self.titles = []
        self.sources_seen = False
        self.source_urls = set()
        self.subtree = None
        self.concepts = {}
        self.concept_labels = []
        self.keypoint_seen = False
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
        self.pre_has_code = False
        self.check_manual_tokens = False
        self.number = None
        self.block = None

    def start_capture(self, tag):
        self.capture = (tag, self.getpos()[0], [])
        self.capture_depth = len(self.stack)

    def handle_startendtag(self, tag, attrs):
        # HTMLParser emits an extra end event for XHTML-style void tags.
        if tag in VOID:
            self.handle_starttag(tag, attrs)
        else:
            super().handle_startendtag(tag, attrs)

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
        if tag == "h3" and "bc-text" not in scope:
            self.warn("H3는 목차에 포함하지 않고 본문에만 배치")
        if "bc-reference" in classes or (tag == "a" and "bc-text" in scope):
            self.warn("독립 출처를 글 하단 bc-sources로 이동")
        if "bc-text" in scope and self.sources_seen:
            self.warn("bc-sources는 본문의 마지막 요소로 배치")
        if "bc-source-group" in classes and "bc-sources" not in scope:
            self.warn("bc-source-group을 bc-sources 바로 아래에 배치")
        if "bc-sources" in classes:
            if self.sources_seen or tag != "div" or "bc-text" not in scope:
                self.warn("div.bc-sources는 bc-text 바로 아래 한 번만 사용")
            self.sources_seen = True
        paragraph = tag == "p" and "bc-text" in scope and not classes.intersection(BLOCK_GROUPS)
        if "bc-keypoint" in classes and not paragraph:
            self.warn("bc-keypoint는 본문 직속 p에만 사용")
        if "bc-concept" in classes and (tag != "strong" or parent != "p" or len(self.stack) < 2
                or "bc-text" not in self.stack[-2][1] or "bc-keypoint" in scope):
            self.warn("bc-concept는 일반 본문 p 바로 아래 strong에만 사용")
        # Reuse the parser events for one prose paragraph or the source list at a time.
        if self.subtree is None and tag not in VOID and (paragraph or "bc-sources" in classes):
            self.subtree = TreeBuilder()
            self.subtree_depth = len(self.stack)
            self.subtree_line = self.getpos()[0]
            self.collecting_sources = "bc-sources" in classes
        if self.subtree is not None:
            self.subtree.start(tag, props)
            if tag in VOID:
                self.subtree.end(tag)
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
            if tag in TEXT_ROWS and not classes.intersection(BLOCK_GROUPS):
                self.prose = []
                self.start_capture(tag)
        if self.capture and tag == "br":
            self.capture[2].append(" ")
        if self.capture and self.capture[0] in TEXT_ROWS and tag in {"a", "code", "br"}:
            if not any(t in {"a", "code"} for t, _ in self.stack):
                self.prose.append({"a": "\uFFFC", "code": "X", "br": " "}[tag])
        if tag == "h2":
            if "bc-text" not in scope:
                raise ValueError("Heading outside bc-text")
            self.keypoint_seen = False
            self.headings.append(props.get("id"))
            self.start_capture(tag)
        if tag == "a" and "toc" in scope:
            self.start_capture(tag)
            self.targets.append(props.get("href"))
        if (parent == "h2" and tag == "span") or (parent == "a" and tag == "b" and self.in_toc()):
            self.number = []
        if self.block is not None and tag != "span":
            raise ValueError("Escape markup inside code blocks")
        if self.block is not None and self.check_manual_tokens:
            self.warn("코드 블록에서 언어 지정과 수동 구문 강조를 함께 사용하지 않기")
            self.check_manual_tokens = False
        if parent == "code" and self.block is None:
            self.warn("인라인 code에는 태그 없이 텍스트만 사용")
        if tag == "code" and parent != "pre" and classes:
            self.warn("인라인 code에서 클래스를 제거하고 구문 강조는 pre 안에만 적용")
        if tag == "pre":
            self.pre_has_code = False
            if "bc-example" not in scope:
                raise ValueError("Missing bc-example")
        if parent == "pre":
            if tag != "code" or self.pre_has_code:
                raise ValueError("Expected one code block per pre")
            self.pre_has_code = True
            languages = [name for name in classes if re.fullmatch(r"(?:language|lang)-[\w.+#-]+", name)]
            skip = bool(classes.intersection({"nohighlight", "no-highlight"}))
            if len(languages) + int(skip) != 1:
                self.warn("코드 블록의 자동 추측 방지를 위해 언어 지정과 nohighlight 중 하나만 선택")
            self.check_manual_tokens = len(languages) == 1 and not skip
            self.block = []
        if tag not in VOID:
            self.stack.append((tag, classes))

    def in_toc(self):
        return any("toc" in classes for _, classes in self.stack)

    def warn(self, message, line=None):
        self.warnings.append(f"{line or self.getpos()[0]}행: {message}")

    def review_emphasis(self, paragraph, line):
        inline_count = sum(1 for _ in paragraph.iter("code"))
        if inline_count >= 4:
            self.warn(f"한 문단에 인라인 코드 {inline_count}곳. 반복 예시와 문단 구분 검토", line)
        bold_count = sum(node.tag in {"strong", "b"} for node in paragraph.iter())
        if "bc-keypoint" in paragraph.get("class", "").split():
            if self.keypoint_seen:
                self.warn("H2 한 절에 bc-keypoint는 최대 한 번 사용", line)
            self.keypoint_seen = True
            if (len(paragraph) != 1 or paragraph[0].tag != "strong" or bold_count != 1
                    or not text_of(paragraph[0]) or (paragraph.text or "").strip()
                    or (paragraph[0].tail or "").strip()):
                self.warn("p.bc-keypoint 안에 결론을 담은 strong 하나만 사용", line)
            return
        if bold_count > 2:
            self.warn("한 문단에 강조 세 곳 이상", line)
        for node in paragraph.findall("strong"):
            if "bc-concept" not in node.get("class", "").split():
                continue
            label = text_of(node)
            term = label.casefold()
            if not term or len(node):
                self.warn("bc-concept 안에는 개념명만 텍스트로 작성", line)
                continue
            self.concept_labels.append(label)
            if term in self.concepts:
                self.warn(f"bc-concept 중복 강조 (첫 표시 {self.concepts[term]}행)", line)
            else:
                self.concepts[term] = line

    def review_sources(self, section):
        if (len(section) < 2 or section[0].tag != "strong"
                or text_of(section[0]) != "참고 자료"):
            self.warn("bc-sources에 strong 제목 ‘참고 자료’와 출처 그룹 필요")
            return
        for group in section[1:]:
            if (group.tag != "div" or "bc-source-group" not in group.get("class", "").split()
                    or len(group) != 2 or group[0].tag != "strong" or not text_of(group[0])
                    or group[1].tag != "ul" or not len(group[1])):
                self.warn("bc-source-group에 strong 분류명과 ul 목록 필요")
                continue
            for item in group[1]:
                if (item.tag != "li" or len(item) != 1 or item[0].tag != "a"
                        or not item[0].get("href", "").strip() or not text_of(item[0])):
                    self.warn("bc-sources의 li마다 URL과 제목을 갖춘 링크 하나 필요")
                    continue
                url = item[0].get("href").strip()
                if url in self.source_urls:
                    self.warn("bc-sources에 중복 URL")
                self.source_urls.add(url)

    def review_text(self):
        tag, line, chunks = self.capture
        self.capture = None
        text = " ".join("".join(chunks).split())
        if tag == "h2":
            if not text:
                raise ValueError("Missing heading title")
            if text == "참고 자료":
                self.warn("참고 자료는 번호와 목차 없이 bc-sources에 배치", line)
            self.titles.append((text, line))
            return
        if tag == "a":
            if not text:
                raise ValueError("Missing TOC label")
            if text in self.labels:
                self.warn("목차 중복", line)
            self.labels.append(text)
            return
        prose = "".join(self.prose).strip()
        # A standalone citation can also interrupt a paragraph. A Korean
        # particle directly following the link keeps it in the sentence.
        if (re.search(r"[.!?。]\s*\uFFFC(?=\s|$|[·,|/]\s*\uFFFC)", prose)
                or re.fullmatch(r"(?:(?:관련\s*문서|참고\s*자료|출처)\s*[:：]?\s*)?"
                                r"\uFFFC(?:[\s·,|/]*\uFFFC)*", prose)):
            self.warn("독립 출처를 글 하단 bc-sources로 이동", line)
        if tag != "p":
            return
        self.paragraphs += 1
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
        if self.subtree is not None:
            if self.collecting_sources and data.strip() and self.stack[-1][0] in {"div", "ul", "li"}:
                self.warn("bc-sources의 제목과 링크 바깥에 본문이 남아 있음")
            self.subtree.data(data)
        elif self.sources_seen and data.strip() and self.stack and "bc-text" in self.stack[-1][1]:
            self.warn("bc-sources 뒤에 본문이 남아 있음")
        if self.capture and self.number is None:
            self.capture[2].append(data)
            if self.capture[0] in TEXT_ROWS and not any(t in {"a", "code"} for t, _ in self.stack):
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
        if tag == "pre" and not self.pre_has_code:
            raise ValueError("Expected one code block per pre")
        if self.subtree is not None:
            self.subtree.end(tag)
            if len(self.stack) == self.subtree_depth:
                node = self.subtree.close()
                self.subtree = None
                if self.collecting_sources:
                    self.review_sources(node)
                else:
                    self.review_emphasis(node, self.subtree_line)
        if tag == "details":
            if not self.summary_seen:
                raise ValueError("Missing summary")
            self.summary_seen = None
        if self.capture and len(self.stack) == self.capture_depth:
            self.review_text()
        if tag == "code" and self.block is not None:
            self.blocks.append("".join(self.block))
            self.block = None
        if tag in {"span", "b"} and self.number is not None:
            self.numbers[tag].append("".join(self.number).strip())
            self.number = None

    def handle_decl(self, decl):
        raise ValueError("Expected fragment, not a document")


def extract(fragment, warnings=None, *, expected_sources=None, expected_concepts=None):
    parser = Article()
    parser.feed(fragment)
    parser.close()
    if parser.stack or parser.parts != PARENTS.keys() or not parser.headings:
        raise ValueError("Incomplete Book Club layout")
    numbers = [f"{n:02}" for n in range(1, len(parser.headings) + 1)]
    ids = ["bc-part" + n for n in numbers]
    if parser.headings != ids or parser.targets != ["#" + name for name in ids]:
        raise ValueError("Check TOC links and heading ids")
    if any(group != numbers for group in parser.numbers.values()):
        raise ValueError("Check TOC and heading numbers")
    if parser.long_count * 10 > parser.paragraphs:
        parser.warnings.append(f"120자 초과 문단 비율 10% 초과 ({parser.long_count}/{parser.paragraphs})")
    for label, (heading, line) in zip(parser.labels, parser.titles):
        if label != heading:
            parser.warn(f"목차와 소제목 완전 일치 필요 ('{label}' ↔ '{heading}')", line)
    if expected_sources is not None:
        if not isinstance(expected_sources, list) or not all(
                isinstance(url, str) and url.strip() for url in expected_sources):
            raise ValueError("Expected a JSON array of source URLs")
        if set(expected_sources) != parser.source_urls:
            raise ValueError("Reference URLs differ from the reviewed source list")
    if expected_concepts is not None:
        if not isinstance(expected_concepts, list) or not all(
                isinstance(label, str) and label.strip() for label in expected_concepts):
            raise ValueError("Expected a JSON array of concept labels")
        if [" ".join(label.split()) for label in expected_concepts] != parser.concept_labels:
            raise ValueError("Concept labels or their order differ from the reviewed list")
    if warnings is not None:
        warnings.extend(parser.warnings)
    return parser.blocks


def read_list(path):
    if path is None:
        return None
    values = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(values, list):
        raise ValueError(f"Expected a JSON array in {path}")
    return values


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("html", type=Path)
    cli.add_argument("--expected", type=Path, help="JSON string array of reviewed code blocks")
    cli.add_argument("--expected-sources", type=Path, help="JSON array of reviewed endnote URLs")
    cli.add_argument("--expected-concepts", type=Path, help="JSON array of reviewed concept labels in reading order")
    cli.add_argument("--review", action="store_true", help="Return 1 for editorial review warnings")
    args = cli.parse_args()
    try:
        warnings = []
        blocks = extract(args.html.read_text(encoding="utf-8"), warnings,
                         expected_sources=read_list(args.expected_sources),
                         expected_concepts=read_list(args.expected_concepts))
        for warning in warnings:
            print(f"경고 {warning}", file=sys.stderr)
        if args.expected and read_list(args.expected) != blocks:
            raise ValueError("Published code differs from reviewed blocks")
    except (ValueError, OSError) as error:
        cli.error(str(error))
    print(json.dumps(blocks, ensure_ascii=False))
    if args.review and warnings:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
