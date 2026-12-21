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
