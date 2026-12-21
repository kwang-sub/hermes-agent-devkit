"""Check native question inputs and workflow guidance. No live user interaction."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(relative):
    return (ROOT / relative).read_text(encoding="utf-8")


class AuthorIntakeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.forms = json.loads(read("templates/author-questions.json"))
        cls.intake = read("references/author-intake.md")
        cls.skill = read("SKILL.md")

    def test_hermes_question_batches(self):
        for name, payload in self.forms.items():
            with self.subTest(name=name):
                self.assertEqual(set(payload), {"questions"})
                questions = payload["questions"]
                self.assertTrue(1 <= len(questions) <= 5)
                self.assertEqual(len(questions), len({q["question"] for q in questions}))
                for q in questions:
                    self.assertLessEqual(set(q), {"question", "choices", "multi_select"})
                    self.assertTrue(q["question"].strip())
                    if "choices" not in q:
                        continue
                    self.assertIs(q["multi_select"], False)
                    options = q["choices"]
                    self.assertTrue(2 <= len(options) <= 4)
                    self.assertEqual(len(options), len(set(options)))
                    for option in options:
                        self.assertTrue(option.strip())
                        self.assertNotIn("(Recommended)", option)
                        self.assertNotIn(option, ("기타", "직접 입력", "Other"))

    def test_distinct_briefs_and_open_presentation_constraints(self):
        for name in ("blog", "ppt"):
            self.assertEqual(len(self.forms[name]["questions"]), 5)
        blog = self.forms["blog"]["questions"]
        ppt = self.forms["ppt"]["questions"]
        self.assertIn("C안", blog[2]["choices"][0])
        self.assertIn("비교표", blog[3]["choices"][0])
        self.assertIn("청중", ppt[1]["question"])
        self.assertIn("부록", ppt[3]["choices"][0])
        self.assertNotIn("choices", ppt[4])
        self.assertIn("발표 시간", ppt[4]["question"])

    def test_confirmation_cannot_select_design_or_approve_changes(self):
        self.assertEqual(len(self.forms["confirm"]["questions"]), 1)
        confirm = self.forms["confirm"]["questions"][0]["choices"]
        preview = self.forms["preview"]["questions"][0]["choices"]
        self.assertIn("보류", confirm)
        self.assertIn("보류", preview)
        self.assertFalse(set(confirm) & {"A안", "B안", "작업 진행"})
        self.assertTrue({"A안", "B안"} <= set(preview))

    def test_native_intake_precedes_drafts_in_both_routes(self):
        route = "references/author-intake.md"
        self.assertLess(self.skill.index(route), self.skill.index("## 작업 순서"))
        for path in ("references/blog-writing.md", "references/html-preview.md"):
            self.assertIn(route, read(path))
        for token in ("초안·시안 생성 전에", "`clarify`를 실제 호출", "요약 확인 한 문항"):
            self.assertIn(token, self.skill)
        self.assertIn("templates/author-questions.json", self.intake)

    def test_followup_intake_is_distinct_from_url_handoff(self):
        review = self.intake.split("## 3.")[1]
        self.assertLess(review.index("현재 시안 URL"), review.index("별도 `clarify`"))
        self.assertIn("URL을 전달하지 못했다면 선택을 요청하지 않는다", review)
        self.assertIn("적용·수정·보류", review)
        self.assertIn("새 회차와 URL", review)
        self.assertIn("중복 질문하지 않는다", review)

    def test_locked_or_partial_answers_do_not_complete_intake(self):
        for token in ("outcome=submitted", "status=answered", "user_response", "timed_out",
                      "locked answers", "skipped", "unanswered", "cancelled", "undelivered",
                      "문답 미완료", "일반 채팅", "변경 승인"):
            self.assertIn(token, self.intake)

    def test_all_guides_use_endnotes_for_bookclub(self):
        for name in ("sources", "format-routing", "blog-readability"):
            guide = read(f"references/{name}.md")
            self.assertNotIn("div.bc-reference", guide)
            self.assertIn("하단" if name != "blog-readability" else "맨 아래", guide)

    def test_blog_uses_original_inventory_and_preview_before_delivery(self):
        blog = read("references/blog-writing.md")
        self.assertLess(blog.index("원본과 대조"), blog.index("## 블로그 HTML 시안"))
        for token in ("하위 개념", "비교표", "시안 제시 / 사용자 선택 대기", "검증한 `mock-review` URL로만 제시"):
            self.assertIn(token, blog)
        review = read("references/review-checklist.md")
        self.assertIn("--expected-sources", review)
        self.assertIn("슬라이드·발표 노트·부록", review)


if __name__ == "__main__":
    unittest.main()
