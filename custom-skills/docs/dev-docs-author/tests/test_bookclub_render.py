"""Exercise the read-only browser probe against synthetic DOM text and computed styles."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest


PROBE = Path(__file__).resolve().parents[1] / "scripts" / "check_bookclub_render.js"
NODE = shutil.which("node")

# The actual JS is evaluated as-is. Keep article text out of diagnostics.
DOM = """
const getComputedStyle = el => el.style;
const NodeFilter = {SHOW_TEXT: 4};
function element(parentElement, css = {}, classList = []) {
  return {parentElement, classList, style: {
    visibility: "visible", opacity: "1", filter: "none", mixBlendMode: "normal",
    color: "rgb(236, 242, 250)", backgroundImage: "none",
    backgroundColor: "rgba(0, 0, 0, 0)", ...css
  }};
}
const pre = element(null, {backgroundColor: "rgb(18, 35, 45)"});
const code = element(pre);
const token = element(code, {color: "rgb(166, 38, 164)"}, ["hljs-keyword"]);
const text = (parentElement, width = 20, nodeValue = "private") => ({parentElement, width, nodeValue});
const body = {querySelectorAll: selector => selector === "pre > code" ? blocks : []};
const document = {
  querySelectorAll: () => [body],
  createTreeWalker(nodes) {const iter = nodes.values(); return {nextNode: () => iter.next().value};},
  createRange: () => ({
    selectNodeContents(node) { this.width = node.width; },
    getClientRects() { return [{width: this.width, height: 14}]; }
  })
};
"""


@unittest.skipUnless(NODE, "Render probe tests require Node.js")
class ContrastTests(unittest.TestCase):
    def audit(self, fixture):
        source = DOM + fixture + "\nconst result = " + PROBE.read_text(encoding="utf-8")
        result = subprocess.run([NODE, "-e", source + "\nconsole.log(JSON.stringify(result));"],
                                capture_output=True, text=True, check=True, timeout=10)
        self.assertNotIn("private", result.stdout)
        return json.loads(result.stdout)[0]["codeContrast"]

    def test_nested_token_uses_pre_background_and_one_based_block_number(self):
        report = self.audit('const blocks = [[text(code), text(code, 10, "  ")], [text(token)]];')
        self.assertEqual(report["checked"], 2)
        self.assertEqual(report["failures"], 1)
        self.assertAlmostEqual(report["minimum"], 2.633930779)
        self.assertEqual(report["examples"][0]["block"], 2)
        self.assertEqual(report["examples"][0]["token"], "hljs-keyword")

    def test_transparency_and_hidden_or_unsupported_layers(self):
        report = self.audit("""
        const blocks = [[text(token, 0), text(element(token, {visibility: "hidden"})),
          text(element(token, {opacity: "0"})), text(element(code, {backgroundImage: "url(private)"})),
          text(element(code, {color: "oklab(1 0 0)"})), text(element(null)),
          text(element(code, {opacity: "0.75"}))]];
        """)
        self.assertEqual(report["hidden"], 3)
        self.assertEqual(report["unknown"], 4)
        self.assertEqual(report["failures"], 0)
        self.assertEqual(report["checked"], 0)
        self.assertIsNone(report["minimum"])

    def test_ink_alpha_and_nearest_opaque_background(self):
        report = self.audit("""
        const paper = element(code, {backgroundColor: "rgb(255, 255, 255)"});
        const blocks = [[text(element(paper, {color: "rgba(0, 0, 0, 0.5)"})),
                         text(element(paper, {color: "rgb(0, 0, 0)"}))]];
        """)
        self.assertEqual(report["failures"], 1)
        self.assertAlmostEqual(report["minimum"], 3.976653025)

    def test_just_below_threshold_fails_without_rounding_and_examples_are_bounded(self):
        report = self.audit("""
        const v = 255 * (1.055 * ((4.499 - 1) * 0.05) ** (1 / 2.4) - 0.055);
        const near = element(code, {backgroundColor: "rgb(0, 0, 0)", color: "rgb(" + [v,v,v] + ")"});
        const blocks = [Array(12).fill(text(near))];
        """)
        self.assertAlmostEqual(report["minimum"], 4.499)
        self.assertEqual(report["failures"], 12)
        self.assertEqual(len(report["examples"]), 10)
