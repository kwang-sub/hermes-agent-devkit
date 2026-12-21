"""Exercise the published fragment contract without executing article content."""
import json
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
    def test_warnings_leave_json_and_exit_status_intact(self):
        with tempfile.TemporaryDirectory() as tmp:
            article = Path(tmp) / "post.html"
            article.write_text(BODY.replace('입력값 확인', '가' * 15), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/check_bookclub.py"), str(article)],
                capture_output=True, text=True, timeout=10, check=True)
            self.assertIn("목차 14자 초과", result.stderr)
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
        for size in (14, 15):
            body = BODY.replace('입력값 확인', '가'*size)
            self.assertEqual('14자' in warnings(body), size > 14)
        self.assertIn('중복', warnings(BODY.replace('입력값 확인', '저장 요청')))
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
            ('<code><span', '<code><div></div><span'),
            ('<p>', '<p onclick="run()">'),
            ('<p>', '<p><a href="javascript:run()">link</a>'),
            ('<p>', '<script>run()</script><p>'),
            ('<p>', '<style>body{display:none}</style><p>'),
        ]:
            with self.subTest(after=after), self.assertRaises(ValueError):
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
