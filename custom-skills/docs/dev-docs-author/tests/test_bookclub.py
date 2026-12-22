"""Exercise the published fragment contract without executing article content."""
import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_bookclub import extract

BODY = (ROOT / "templates/bookclub-post.html").read_text(encoding="utf-8")


class BookClubTests(unittest.TestCase):
    def review(self, body):
        warnings = []
        extract(body, warnings)
        return " ".join(warnings)

    def test_endnotes_replace_loose_links_but_keep_inline_citations(self):
        link = '<a href="https://react.dev/">React의 목록과 key</a>'
        sentence = '링크에는 <code>props.topic.id</code>를 씁니다.'
        next_topic = '<p class="bc-break">타입에 <code>title: string</code>을 씁니다.</p>'
        def insert(html):
            return self.review(BODY.replace('<p>', html + next_topic + '<p>', 1))
        self.assertIn('bc-sources', insert(f'<p>{sentence} <strong>{link}</strong></p>'))
        self.assertIn('bc-sources', insert(f'<p>{sentence}</p><div class="bc-reference">{link}</div>'))
        self.assertIn('bc-sources', insert(f'<p>{link}</p>'))
        self.assertIn('bc-sources', insert(f'<p><strong>관련 문서</strong> {link}</p>'))
        self.assertIn('bc-sources', insert(link))
        self.assertIn('bc-sources', insert(f'<div><b>관련 문서</b> {link}</div>'))
        self.assertNotIn('bc-sources', insert(f'<div>설명은 {link}에서 확인하세요.</div>'))
        self.assertNotIn('bc-sources', insert(f'<p>설명은 {link}에서 확인하세요.</p>'))
        self.assertNotIn('bc-sources', insert(f'<p>{sentence} {link}에서 확인하세요.</p>'))
        self.assertIn('bc-sources', insert(f'<p>{sentence} {link} · {link}</p>'))

    def test_styled_standalone_citations_are_not_inline_prose(self):
        link = '<a href="https://react.dev/">React</a>'
        for row in (f'<div class="legend">관련 문서 {link}</div>',
                    f'<strong>{link}</strong>',
                    f'<span><span>출처</span> {link}</span>'):
            with self.subTest(row=row):
                self.assertIn("bc-sources", self.review(BODY.replace("<p>", row + "<p>", 1)))
        prose = f'<div class="legend">{link}에서 선택 기준을 확인하세요.</div>'
        self.assertEqual(self.review(BODY.replace("<p>", prose + "<p>", 1)), "")

    def test_self_closing_break_in_toc_is_whitespace(self):
        fragment = BODY.replace("> 입력값과 화면 표시</a>", "> 입력값과<br/>화면 표시</a>")
        self.assertNotEqual(fragment, BODY)
        self.assertEqual(self.review(fragment), "")

    def test_reference_between_topics_is_flagged_even_on_one_line(self):
        combined = ('<p>링크에는 <code>props.topic.id</code>를 씁니다. '
                    '<strong><a href="https://react.dev/">React의 목록과 key</a>&nbsp;</strong>'
                    '타입에 <code>title: string</code>을 지정합니다.</p>')
        self.assertIn("bc-sources", self.review(BODY.replace("<p>", combined + "<p>", 1)))

    def test_toc_matches_whole_heading_after_whitespace_normalization(self):
        def check(label, title):
            body = BODY.replace("> 입력값과 화면 표시</a>", f"> {label}</a>")
            return self.review(body.replace("</span>입력값과 화면 표시", f"</span>{title}"))

        self.assertIn("완전 일치", check("React", "React의 상태 관리"))
        self.assertIn("완전 일치", check("useState", "usestate"))
        self.assertIn("bc-sources", check("참고 자료", "참고 자료"))
        self.assertEqual(check("React<br>상태", "React 상태"), "")
        self.assertEqual(check("React &amp; Next.js", "React&nbsp;&amp;   <code>Next.js</code>"), "")
        title = "React, Next.js, TypeScript의 역할과 동작 원리"
        self.assertEqual(check(title, title), "")

    def test_optional_h3_only_in_body(self):
        self.assertEqual(self.review(re.sub(r"<h3>.*?</h3>", "", BODY)), "")
        self.assertIn("H3", self.review(BODY.replace('<div class="toc">', '<div class="toc"><h3>세부 주제</h3>')))

    def test_definition_is_unique_across_sections_even_with_case_and_spacing(self):
        first = '<p><strong class="bc-concept">React 상태</strong>는 컴포넌트의 기억입니다.</p>'
        repeat = '<p><strong class="bc-concept"> react&nbsp; 상태 </strong></p>'
        sample = BODY.replace('<h3>', first + '<h3>', 1)
        second = '<h2 id="bc-part02">'
        self.assertEqual(self.review(sample), "")
        self.assertIn("bc-concept 중복", self.review(sample.replace(second, repeat + second)))
        end = '<div class="bc-sources">'
        self.assertIn("bc-concept 중복", self.review(sample.replace(end, repeat + end)))
        self.assertEqual(self.review(sample.replace(second, '<p><code>React 상태</code></p>' + second)), "")

    def test_emphasis_is_optional_and_limited_to_prose(self):
        sample = re.sub(r'<p class="bc-keypoint">.*?</p>', '', BODY)
        sample = re.sub(r'(<p>.*?)<strong[^>]*>(.*?)</strong>', r'\1\2', sample)
        self.assertEqual(self.review(sample), "")
        many = "<strong>가</strong><b>나</b><strong>다</strong>"
        sample = sample.replace("<td>", f"<td>{many}", 1)
        sample = sample.replace('실무 팁</strong><p>', '실무 팁</strong><p>' + many)
        self.assertEqual(self.review(sample), "")
        row = '<p><strong class="bc-concept">상태</strong><strong>원리</strong>' + '<code>id</code>' * 3
        self.assertEqual(self.review(sample.replace("<p>", row + "</p><p>", 1)), "")
        self.assertIn("강조 세 곳", self.review(sample.replace("<p>", row + "<b>결과</b></p><p>", 1)))

    def test_concept_requires_plain_text_in_a_prose_strong(self):
        concept = '<strong class="bc-concept">상태</strong>'
        for row in (f"<h3>{concept}</h3>", '<p><code class="bc-concept">id</code></p>',
                    f'<p class="bc-keypoint">{concept}</p>', f'<p><span>{concept}</span></p>',
                    '<p><strong class="bc-concept"> </strong></p>',
                    '<p><strong class="bc-concept"><code>state</code></strong></p>'):
            with self.subTest(row=row):
                self.assertIn("bc-concept", self.review(BODY.replace('<h3>', row + '<h3>', 1)))

    def test_only_h2_resets_keypoints(self):
        key = '<p class="bc-keypoint"><strong>입력과 저장</strong></p>'
        sample = BODY.replace("<h3>", key + "<h3>", 1)
        self.assertEqual(self.review(sample), "")
        self.assertIn("H2 한 절", self.review(sample.replace("</h3>", "</h3>" + key, 1)))
        self.assertEqual(self.review(sample.replace("입력과 저장", "<code>value</code>의 변화")), "")
        for invalid in ('<p class="bc-keypoint">결론</p>', '<div class="bc-keypoint">결론</div>',
                        key.replace("입력과 저장", "입력과 <b>저장</b>"),
                        key.replace("</strong>", "</strong>추가"), key.replace("입력과 저장", "")):
            with self.subTest(invalid=invalid):
                self.assertIn("bc-keypoint", self.review(BODY.replace("<h3>", invalid + "<h3>", 1)))

    def test_bookclub_distinguishes_concepts_from_inline_and_block_code(self):
        css = (ROOT / "templates/bookclub.css").read_text(encoding="utf-8")
        rules = css.split("본문 강조 시작 */")[1].split("/* Book Club A+ 본문 강조 끝")[0]
        self.assertIn('<strong class="bc-concept">', BODY)
        self.assertIn('<code>value</code>', BODY)
        self.assertIn('.bc-note .bc-grid > .bc-text :not(pre) > code', rules)
        self.assertIn('#article-view .bc-note .bc-text :not(pre) > code', rules)
        for prop, value in (("background", "transparent"), ("padding", "0"), ("border-radius", "0")):
            self.assertRegex(rules, rf':not\(pre\) > code\s*\{{[^}}]*{prop}: {value} !important')
        self.assertNotRegex(rules, r'pre\s*>\s*code\s*\{')
        self.assertRegex(rules, r'strong\.bc-concept\s*\{[^}]*background: #e1f4ee')
        self.assertRegex(rules, r'> p > strong\s*\{[^}]*background: transparent')
        self.assertRegex(rules, r'p\.bc-keypoint > strong\s*\{[^}]*color: #00695e')
        self.assertRegex(css, r'\.bc-text > h3\s*\{[^}]*text-align: center')

    def test_concept_labels_match_reviewed_order_and_spelling(self):
        first = '<strong class="bc-concept">React&nbsp; 상태</strong>'
        sample = BODY.replace("<p>", f"<p>{first}</p><p>", 1)
        labels = ["React 상태", "value 프로퍼티"]
        self.assertEqual(extract(sample, expected_concepts=labels), extract(BODY))
        no_concepts = BODY.replace(' class="bc-concept"', '')
        self.assertEqual(extract(no_concepts, expected_concepts=[]), extract(BODY))
        for expected in (labels[::-1], labels[1:], ["react 상태", labels[1]], [], [1], [" "], "props"):
            with self.subTest(expected=expected), self.assertRaises(ValueError):
                extract(sample, expected_concepts=expected)
        for replaced in ('React 상태', '<strong>React 상태</strong>',
                         '&lt;strong class="bc-concept"&gt;React 상태&lt;/strong&gt;'):
            with self.subTest(replaced=replaced), self.assertRaises(ValueError):
                extract(sample.replace(first, replaced), expected_concepts=labels)

    def test_expected_concepts_cli_preserves_code_json_and_rejects_null(self):
        with tempfile.TemporaryDirectory() as tmp:
            expected = Path(tmp) / "concepts.json"
            for labels, status in ((["value 프로퍼티"], 0), (None, 2), ([], 2)):
                expected.write_text(json.dumps(labels), encoding="utf-8")
                result = subprocess.run(
                    [sys.executable, str(ROOT / "scripts/check_bookclub.py"),
                     str(ROOT / "templates/bookclub-post.html"), "--expected-concepts", str(expected), "--review"],
                    capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, status, result.stderr)
                if not status:
                    self.assertEqual(json.loads(result.stdout), extract(BODY))

    def test_inline_code_is_plain_text_even_in_tables_and_callouts(self):
        for anchor in ("<p>", "<td>", "실무 팁</strong><p>"):
            for code in ('<code class="hljs">title</code>', '<code class="language-ts">id</code>',
                         '<code><strong>id</strong></code>', '<code><code>id</code></code>'):
                with self.subTest(anchor=anchor, code=code):
                    self.assertIn("인라인 code", self.review(BODY.replace(anchor, anchor + code, 1)))
            valid = '<code>&lt;Topic /&gt;</code>'
            self.assertEqual(self.review(BODY.replace(anchor, anchor + valid, 1)), "")

    def test_language_and_manual_tokens_belong_to_block_code(self):
        self.assertIn('<pre><code class="nohighlight"><span', BODY)
        legacy = BODY.replace(' class="nohighlight"', '')
        self.assertIn("자동 추측", self.review(legacy))
        self.assertEqual(extract(legacy), extract(BODY))
        explicit = legacy.replace("<pre><code>", '<pre><code class="language-javascript">')
        explicit = explicit.replace('<span class="bc-c7adff">const</span>', 'const')
        self.assertEqual(extract(explicit), extract(BODY))
        self.assertEqual(self.review(explicit), "")

    def test_one_explicit_highlighting_mode_per_block(self):
        for mode in ("hljs", "language-", "language-typescript lang-js"):
            with self.subTest(mode=mode):
                sample = BODY.replace('class="nohighlight"', f'class="{mode}"')
                self.assertIn("자동 추측", self.review(sample))
                self.assertEqual(extract(sample), extract(BODY))

    def test_upgrade_css_is_self_contained_for_existing_bookclub_posts(self):
        css = (ROOT / "templates/bookclub.css").read_text(encoding="utf-8")
        patch = css.split("/* Book Club A+ v0.8.3 보완 시작 */")[1].split("/* Book Club A+ v0.8.3 보완 끝 */")[0]
        self.assertIn('<table class="bc-compact-key">', BODY)
        for rule in ("strong.bc-concept", "text-wrap: wrap", "text-wrap: balance", "min-width: 9em",
                     ".bc-compact-key", "white-space: nowrap", "overflow-x: auto"):
            self.assertIn(rule, patch)
        for token in ("keyword", "attr", "name", "string", "title", "built_in"):
            self.assertIn(".bc-example pre code .hljs-" + token, patch)
        self.assertNotIn(".bc-sources", patch)

    def test_review_flags_dense_prose_without_touching_examples_or_tables(self):
        item = '<code>id</code>'
        for count in (3, 4, 5):
            sample = BODY.replace("<p>", "<p>" + item * count + "</p><p>", 1)
            self.assertEqual("인라인 코드" in self.review(sample), count >= 4)
            self.assertEqual(extract(sample), extract(BODY))
        self.assertEqual(self.review(BODY.replace("<td>", "<td>" + item * 5, 1)), "")
        nested = "<p><strong>" + item * 2 + "</strong>" + item * 2 + "</p>"
        self.assertIn("인라인 코드 4곳", self.review(BODY.replace("<p>", nested + "<p>", 1)))

    def test_one_code_per_pre_cannot_be_satisfied_by_total_count(self):
        for bad in ('<pre><code>a</code><code>b</code></pre><pre></pre>',
                    '<pre></pre><pre><code>a</code><code>b</code></pre>'):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "one code block per pre"):
                extract(BODY.replace("<pre>", bad + "<pre>", 1))

    def test_automatic_highlighting_does_not_mix_with_manual_tokens(self):
        for classes in ("language-javascript", "lang-js", "language-typescript nohighlight"):
            with self.subTest(classes=classes):
                sample = BODY.replace('class="nohighlight"', f'class="{classes}"')
                self.assertIn("언어 지정", self.review(sample))
                self.assertEqual(extract(sample), extract(BODY))
        plain = BODY.replace('<span class="bc-c7adff">const</span>', "const")
        both = plain.replace('class="nohighlight"', 'class="nohighlight language-javascript"')
        self.assertIn("nohighlight", self.review(both))

    def test_sources_are_optional_unique_and_last(self):
        sources = BODY[BODY.index('<div class="bc-sources">'):].rsplit('</div>', 3)[0].strip()
        self.assertEqual(self.review(BODY.replace(sources, "")), "")
        for replacement in (sources * 2, sources + "<p>결론</p>", sources + "결론",
                            f"<blockquote>{sources}</blockquote>", '<div class="bc-sources"></div>',
                            sources.replace('참고 자료', '관련 문서')):
            with self.subTest(replacement=replacement):
                self.assertIn("bc-sources", self.review(BODY.replace(sources, replacement)))

    def test_source_groups_are_nonempty_and_urls_unique_across_groups(self):
        group = re.search(r'<div class="bc-source-group">.*?</div>', BODY, re.S)[0]
        other = '<div class="bc-source-group"><strong>React</strong><ul><li><a href="https://react.dev/">목록</a></li></ul></div>'
        self.assertEqual(self.review(BODY.replace(group, group + other)), "")
        self.assertIn("중복 URL", self.review(BODY.replace(group, group + group.replace("MDN", "JavaScript"))))
        for bad in (other.replace("bc-source-group", "group"), other.replace("React", ""),
                    other.replace("<ul>", "본문<ul>"),
                    other.replace("목록", ""), other.replace('href="https://react.dev/"', ''),
                    re.sub(r"<li>.*?</li>", "", other), re.sub(r"</?li>", "", other)):
            with self.subTest(bad=bad):
                self.assertTrue(self.review(BODY.replace(group, bad)))

    def test_reviewed_sources_catch_missing_sections_and_changed_targets(self):
        url = re.search(r'href="(https://[^"]+)"', BODY)[1]
        without = re.sub(r'<div class="bc-sources">.*?</ul>\s*</div>\s*</div>', '', BODY, flags=re.S)
        self.assertNotIn('class="bc-sources"', without)
        self.assertEqual(extract(without, expected_sources=[]), extract(BODY, expected_sources=[url]))
        for fragment, expected in [(without, [url]), (BODY, [url + '#other']),
                                   (BODY, []), (BODY, url), (BODY, [{}])]:
            with self.subTest(expected=expected):
                with self.assertRaises(ValueError):
                    extract(fragment, expected_sources=expected)

    def test_sentence_count_excludes_code_and_versions(self):
        def insert(text):
            return self.review(BODY.replace('<p>', f'<p>{text}</p><p>', 1))
        self.assertIn("세 문장", insert("첫 문장. 두 번째? 세 번째!"))
        self.assertNotIn("세 문장", insert("Next.js 16.4.6을 씁니다. <code>x. y. z.</code>를 봅니다."))

    def test_long_paragraph_ratio_is_strictly_over_ten_percent(self):
        def check(count):
            sample = re.sub(r'<p[^>]*>.*?</p>', '', BODY)
            paragraphs = '<p>' + '글'*121 + '</p>' + '<p>본문</p>'*(count-1)
            return self.review(sample.replace('<h2', paragraphs+'<h2', 1))
        self.assertNotIn("비율", check(10))
        self.assertIn("1/9", check(9))

    def test_review_exit_codes_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            article = Path(tmp) / "post.html"
            for content, status in [(BODY, 0), (BODY.replace('입력값과 화면 표시', 'props', 1), 1),
                                    (BODY.replace(' class="nohighlight"', ''), 1),
                                    (BODY.replace('<p>', '<p>' + '<code>id</code>' * 4, 1), 1),
                                    (BODY.replace('참고 자료', '관련 문서'), 1),
                                    (BODY.replace('<p>', '<p>' + '<strong>값</strong>' * 3, 1), 1),
                                    (BODY + '<script></script>', 2)]:
                article.write_text(content, encoding="utf-8")
                result = subprocess.run(
                    [sys.executable, str(ROOT / "scripts/check_bookclub.py"), str(article), "--review"],
                    capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, status, result.stderr)
                if status != 2:
                    self.assertEqual(json.loads(result.stdout), extract(content))

    def test_flow_guidance_and_spacing(self):
        css = (ROOT / "templates/bookclub.css").read_text(encoding="utf-8")
        for rule in ('> p.bc-break', '0.85em auto !important', '1.8em !important', '.bc-sources'):
            self.assertIn(rule, css)
        self.assertIn('class="bc-sources"', BODY)
        guide = (ROOT / "references/review-checklist.md").read_text(encoding="utf-8")
        self.assertIn('--review', guide)
        self.assertIn('재검사', guide)

    def test_warnings_leave_json_and_exit_status_intact(self):
        with tempfile.TemporaryDirectory() as tmp:
            article = Path(tmp) / "post.html"
            article.write_text(BODY.replace('입력값과 화면 표시', '입력값', 1), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/check_bookclub.py"), str(article)],
                capture_output=True, text=True, timeout=10, check=True)
            self.assertIn("완전 일치", result.stderr)
            self.assertEqual(json.loads(result.stdout), extract(BODY))

    def test_editorial_signals_and_boundaries(self):
        def warnings(body):
            result = []
            extract(body, result)
            return ' '.join(result)

        self.assertEqual(warnings(BODY), '')
        for size in (120, 121):
            body = BODY.replace('<p>', '<p><strong>' + '가'*size + '</strong></p><p>', 1)
            self.assertEqual('120자' in warnings(body), size > 120)
        self.assertIn('중복', warnings(BODY.replace('입력값과 화면 표시', '저장 요청')))
        self.assertIn('종결어미', warnings(BODY.replace('<p>', '<p>확인합니다.</p>'*3+'<p>', 1)))
        box = '<div class="bc-callout bc-tip"><strong>실무 팁</strong><p>확인</p></div>'
        self.assertIn('연속 강조', warnings(BODY.replace('<h2', box*2+'<h2', 1)))
        self.assertEqual(warnings(BODY.replace('console.log(title);', 'x'*200)), '')

    def test_collapsed_code_is_checked(self):
        body = BODY.replace('<div class="bc-example">', '<details><summary>보기</summary><div class="bc-example">')
        body = body.replace('</pre>\n      </div>', '</pre>\n      </div></details>')
        self.assertEqual(extract(body), extract(BODY))
        for invalid in ('', '<summary onclick="bad()">보기</summary>', '<summary>가</summary>'*2):
            with self.assertRaises(ValueError):
                extract(body.replace('<summary>보기</summary>', invalid))

    def test_css_and_legacy_quote(self):
        css = (ROOT / "templates/bookclub.css").read_text(encoding="utf-8")
        for rule in ('flex-start', 'text-align: left', 'text-align: center', '.bc-keypoint',
                     '.bc-callout', '.bc-warning', '.bc-tip'):
            self.assertIn(rule, css)
        self.assertEqual(extract(BODY.replace('<h2', '<blockquote>기존 인용</blockquote><h2')), extract(BODY))

    def test_template_and_token_spans(self):
        self.assertEqual(extract(BODY), [
            """const title = document.querySelector('input[name="title"]').value;
console.log(title);"""])

    def test_jsx_is_text(self):
        sample = BODY.replace("console.log(title);", "  &lt;Topic /&gt; &amp;&amp; x")
        self.assertTrue(extract(sample)[0].endswith("\n  <Topic /> && x"))

    def test_invalid_fragments(self):
        for before, after in [
            ('href="#bc-part02"', 'href="#bc-part01"'),
            ('id="bc-part02"', 'id="bc-part01"'),
            ('<span>01</span>', '<span>02</span>'),
            ('class="bc-grid"', 'class="grid"'),
            ('class="bc-text"', 'class="body"'),
            ('<pre>', '<pre></pre><pre>'),
            ('<span class="bc-c7adff">', '<div></div><span class="bc-c7adff">'),
            ('<p>', '<p onclick="run()">'),
            ('<p>', '<p><a href="javascript:run()">link</a>'),
            ('<p>', '<script>run()</script><p>'),
            ('<p>', '<style>body{display:none}</style><p>'),
        ]:
            with self.subTest(after=after):
                self.assertIn(before, BODY)
                with self.assertRaises(ValueError):
                    extract(BODY.replace(before, after, 1))

    def test_final_routing_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            article = Path(tmp) / "post.html"
            expected = Path(tmp) / "reviewed.json"
            article.write_text(BODY.replace("console.log(title);", 'push("/topics/1");'),
                               encoding="utf-8")
            for path, status in [("/topics/1", 0), ("/topics/read/1", 2)]:
                snippet = """const title = document.querySelector('input[name="title"]').value;"""
                expected.write_text(json.dumps([snippet + f'\npush("{path}");']), encoding="utf-8")
                result = subprocess.run(
                    [sys.executable, str(ROOT / "scripts/check_bookclub.py"),
                     str(article), "--expected", str(expected)],
                    capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, status, result.stderr)
                if status:
                    self.assertIn("differs", result.stderr)

    def test_fallback_and_style_contract(self):
        routes = (ROOT / "references/format-routing.md").read_text(encoding="utf-8")
        self.assertNotIn("Pandoc이 없으면 Markdown을 제공", routes)
        for rule in ("markdown-it", "직접 HTML 작성", "재승인은 필요 없다", "bc-index"):
            self.assertIn(rule, routes)
        writing = (ROOT / "references/blog-writing.md").read_text(encoding="utf-8")
        for rule in ("존댓말", "한두 문장", "기계적으로", "bc-break"):
            self.assertIn(rule, writing)


if __name__ == "__main__":
    unittest.main()
