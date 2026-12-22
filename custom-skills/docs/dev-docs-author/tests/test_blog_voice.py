"""Policy contracts and non-frontend examples, independent of an installed skill."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_bookclub import extract


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class KoreanBlogVoiceTests(unittest.TestCase):
    def test_route_is_limited_to_rewriting(self):
        for entry in ("SKILL.md", "references/blog-writing.md", "references/writing-policy-ko.md"):
            with self.subTest(entry=entry):
                self.assertIn("blog-voice-ko.md", read(entry))
        scope = read("references/blog-voice-ko.md").split("## 이번 글의 표본")[0]
        for term in ("한국어 블로그", "사용자가 지정한", "단순 변환", "원문 보존", "업무 문서", "API 명세"):
            self.assertIn(term, scope)

    def test_optional_editor_is_not_an_automatic_dependency(self):
        skill = read("SKILL.md")
        self.assertNotIn("humanizer", skill.split("---", 2)[1])
        voice = read("references/blog-voice-ko.md")
        for rule in ("skill_view", "hjongc/humanizer-kr", "Voice rewrite", "자체 윤문",
                     "출처 불명", "참조 누락", "다른 윤문 도구로 이어서 처리하지 않는다"):
            self.assertIn(rule, voice)
        self.assertNotIn("humanizer-ko", voice)

    def test_rewrite_does_not_reuse_or_train_profiles(self):
        prompt = read("references/blog-voice-ko.md").split("> Voice rewrite", 1)[1].split("\n")[0]
        for rule in ("읽거나 적용하지 마세요", "Analyze", "피드백 기록", "저장은 하지 마세요",
                     "기술적 의미를 유지"):
            self.assertIn(rule, prompt)

    def test_review_checks_drift_in_both_directions(self):
        checklist = read("references/review-checklist.md")
        for rule in ("초안에만", "수정본에만", "수치·조건·부정·예외", "실제 앱과 예제",
                     "윤문 도구를 다시 호출하지 않는다"):
            self.assertIn(rule, checklist)

    def test_jpa_troubleshooting_keeps_query_and_conditional_result(self):
        template = read("templates/bookclub-post.html")
        fragment = template.split('<div class="toc">')[0] + """
          <div class="toc">
            <a href="#bc-part01"><b>01</b> JPA에서 주문을 읽으면 쿼리가 몇 번 나갈까요?</a>
            <a href="#bc-part02"><b>02</b> fetch join으로 회원도 함께 조회하기</a>
          </div></div>
          <div class="bc-text">
            <h2 id="bc-part01"><span>01</span>JPA에서 주문을 읽으면 쿼리가 몇 번 나갈까요?</h2>
            <p>주문 10건을 읽는 쿼리는 한 번입니다. 각 주문에서 회원 이름까지 꺼내 보면 어떨까요?</p>
            <p>회원이 모두 다르고 캐시가 비었다면 회원 조회가 10번 더 실행될 수 있습니다.</p>
            <h2 id="bc-part02"><span>02</span>fetch join으로 회원도 함께 조회하기</h2>
            <div class="bc-example"><div class="bc-caption"><b>주문과 회원</b>JPQL</div>
              <pre><code class="nohighlight">select o from OrderEntity o
  left join <span class="bc-c7adff">fetch</span> o.member</code></pre>
            </div>
            <p class="bc-break">같은 주문 10건으로 다시 실행해 보세요. 회원 조회 쿼리가 따로 찍히나요?</p>
          </div></div></div>"""
        warnings = []
        self.assertEqual(extract(fragment, warnings),
                         ["select o from OrderEntity o\n  left join fetch o.member"])
        self.assertEqual(warnings, [])
        extract(fragment.replace("fetch join으로", "다른 방법으로", 1), warnings)
        self.assertTrue(any("완전 일치" in warning for warning in warnings))


if __name__ == "__main__":
    unittest.main()
