import re
import tempfile
import unittest
from pathlib import Path

from docx import Document
import json

import report_layout as L

SKILL = Path(__file__).resolve().parents[1]   # 스킬 폴더
from build_evidence import canonical_reaction, forward_steps
from generate_report import SECTIONS, render_docx, validate_report
import generate_report as G

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "report" / "vortioxetine_evidence.json"


class PipelineTests(unittest.TestCase):
    def report(self):
        """자리 수가 맞는 가짜 보고서. 계약은 절마다 정확한 문단 수를 요구한다."""
        filler = ("Test fixture, not a submitted report. "
                  "This sentence pads the paragraph past the minimum length. ") * 3
        return {"title": "TEST FIXTURE",
                "sections": [{"id": key, "heading": key,
                              "paragraphs": [filler] * L.expected_paragraphs(key)}
                             for key in SECTIONS]}

    def test_reverse_tree_is_exported_in_forward_order(self):
        tree = {"smiles": "CCOC(C)=O", "children": [{"children": [{"smiles": "CCO", "children": [{"children": [{"smiles": "CC=O"}]}]}, {"smiles": "CC(=O)O"}]}]}
        steps = forward_steps(tree)
        self.assertEqual([s["product"] for s in steps], ["CCO", "CCOC(C)=O"])
        self.assertEqual(steps[-1]["reactants"], ["CCO", "CC(=O)O"])

    def test_reaction_matching_ignores_reactant_order(self):
        self.assertEqual(canonical_reaction("O.CCO>>CCO"), canonical_reaction("OCC.O>>OCC"))

    def test_invalid_structure_rejected(self):
        with self.assertRaises(ValueError):
            canonical_reaction("not_a_molecule>>CCO")

    def test_missing_section_rejected(self):
        report = self.report()
        report["sections"].pop()
        with self.assertRaises(ValueError):
            validate_report(report)

    def test_reordered_sections_rejected(self):
        report = self.report()
        report["sections"].reverse()
        with self.assertRaises(ValueError):
            validate_report(report)

    def test_empty_paragraph_rejected(self):
        report = self.report()
        report["sections"][0]["paragraphs"] = [""]
        with self.assertRaises(ValueError):
            validate_report(report)

    def test_docx_matches_the_layout_contract(self):
        """렌더링 결과의 표·그림 수가 레이아웃과 같은지 본다.

        그림이 0 장으로 나온 적이 있어서 이 검사를 둔다. 모델이 문장만 주면 그림은
        렌더러가 넣으므로, 수가 어긋나면 렌더러 쪽이 깨진 것이다.
        """
        if not EVIDENCE.exists():
            self.skipTest("근거 파일이 없다: %s" % EVIDENCE)
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        report = validate_report(self.report(), evidence, content_rules=False)
        want_fig = len([b for sid in SECTIONS for b in L.LAYOUT[sid] if b[0] == "fig"])
        want_tbl = len([b for sid in SECTIONS for b in L.LAYOUT[sid] if b[0] == "table"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "fixture.docx"
            render_docx(report, evidence, path)
            doc = Document(path)
            self.assertEqual(len(doc.tables), want_tbl)
            self.assertEqual(len(doc.inline_shapes), want_fig)

    def test_drug_rules_come_from_the_evidence(self):
        """약물별 규칙이 스킬이 아니라 근거 파일에 있는지 본다.

        스킬에 박아 두면 다른 약물로 돌렸을 때 그 약물의 결론을 요구하며 반려한다.
        """
        bare = L.rules_from({})
        self.assertEqual(bare["required_claims"], {})
        self.assertEqual(bare["corrections"], [])
        self.assertEqual(bare["forbidden_phrases"], L._DEFERRAL)
        if EVIDENCE.exists():
            loaded = L.rules_from(json.loads(EVIDENCE.read_text(encoding="utf-8")))
            self.assertTrue(loaded["corrections"])
            self.assertTrue(loaded["required_claims"])

    def test_out_of_domain_yield_is_not_reported_as_a_number(self):
        """적용범위 밖이라고 판정한 단계에 수율 숫자가 실리지 않는지 본다.

        모델이 낸 값은 적용범위 밖이어도 숫자로는 멀쩡해 보인다. 표가 그걸 그대로
        실어 버리면 읽는 사람은 보고된 수율로 읽는다.
        """
        if not EVIDENCE.exists():
            self.skipTest("근거 파일이 없다: %s" % EVIDENCE)
        import generate_report as G
        evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        doc = Document()
        G.t_yield_per_step(doc, evidence)
        table = doc.tables[0]
        header = [c.text for c in table.rows[0].cells]
        i_ok, i_out = header.index("적용\n가능"), header.index("보고하는\n수율")
        checked = 0
        for row in table.rows[1:]:
            if row.cells[i_ok].text.strip() == "아니오":
                self.assertEqual(row.cells[i_out].text.strip(), "없음")
                self.assertNotIn("%", row.cells[i_out].text)
                checked += 1
        self.assertTrue(checked, "적용범위 밖 단계가 하나도 없어 검사가 비었다")



class SkillDocMatchesCode(unittest.TestCase):
    """SKILL.md 가 코드와 어긋나지 않는지 본다.

    문서와 코드가 따로 놀면 모델이 둘 다 맞추려다 어느 쪽도 못 맞춘다. 실제로 SKILL.md 가
    없는 절 이름(`methods`, `limitations`)과 없는 검사기(`SECTION_PARAGRAPH_CAP`)를 가리키고,
    그림 크기를 코드와 다르게 적어 둔 적이 있다. 기계로 잴 수 있는 것은 기계가 잡는다.
    """

    def setUp(self):
        self.doc = (SKILL / "SKILL.md").read_text(encoding="utf-8")

    def test_skill_section_list_matches_the_code(self):
        """절 구성 목록이 HEADINGS 와 같아야 한다."""
        for sid in L.SECTIONS:
            self.assertIn(L.HEADINGS[sid], self.doc,
                          "SKILL.md 의 절 목록에 '%s' 가 없다. HEADINGS 를 바꾸고 문서를 "
                          "안 고친 것이다." % L.HEADINGS[sid])

    def test_skill_does_not_name_sections_that_do_not_exist(self):
        """없는 절 이름을 가리키지 않아야 한다."""
        for ghost in ("`methods`", "`limitations`"):
            self.assertNotIn(ghost, self.doc,
                             "SKILL.md 가 %s 절을 가리키는데 그런 절이 없다. 실제 절: %s"
                             % (ghost, ", ".join(L.SECTIONS)))

    def test_skill_figure_box_matches_the_renderer(self):
        """그림 상자 크기가 코드와 같아야 한다. 문서가 '같아야 한다' 고 적어 둔 값이다."""
        src = (SKILL / "scripts" / "generate_report.py").read_text(encoding="utf-8")
        m = re.search(r"max_w, max_h = ([\d.]+), ([\d.]+)", src)
        self.assertIsNotNone(m, "generate_report 에서 max_w, max_h 를 못 찾았다")
        self.assertIn("폭 %s인치·높이 %s인치" % (m.group(1), m.group(2)), self.doc,
                      "SKILL.md 의 그림 상자 크기가 코드(%s x %s)와 다르다"
                      % (m.group(1), m.group(2)))

    def test_skill_names_only_constants_that_exist(self):
        """댄 상수·검사기 이름이 스킬 코드 어딘가에 실제로 있어야 한다.

        한 파일만 보면 안 된다. MIN_PT 는 slide_style.py 에, MAX_BODY_CHARS 는
        generate_report.py 에 있다. 어디든 있기만 하면 된다. 없으면 문서가 유령을 가리킨다.
        """
        code = "\n".join(
            p.read_text(encoding="utf-8")
            for p in list((SKILL / "scripts").glob("*.py")) + list((SKILL / "lib").glob("*.py")))
        for name in sorted(set(re.findall(r"`(_[A-Z][A-Z_]{2,}|MAX_[A-Z_]+|MIN_[A-Z_]+)`", self.doc))):
            self.assertIn(name, code,
                          "SKILL.md 가 %s 를 가리키는데 스킬 코드 어디에도 없다" % name)

    def test_skill_states_the_right_figure_line_count(self):
        """SKILL.md 가 양식의 그림 줄 개수를 몇 개라고 적었는지 본다.

        그림을 11 장에서 13 장으로 늘렸을 때 "그림 줄 11 개" 가 네 곳 남았다. 모델이
        제일 먼저 읽는 0 절에도 있었다. 양식에 13 줄이 들어 있는데 11 개라고 읽으면
        모델이 두 줄을 지워도 된다고 볼 수 있다.
        """
        want = len([b for sid in L.SECTIONS for b in L.LAYOUT[sid] if b[0] == "fig"])
        for name in ("SKILL.md", "scripts/finish_report.py"):
            raw = (SKILL / name).read_text(encoding="utf-8")
            for n in re.findall(r"그림 줄 (\d+) 개", raw) + re.findall(r"\]\(경로\) 줄 (\d+) 개", raw):
                self.assertEqual(int(n), want,
                                 "%s 가 그림 줄을 %s 개라고 적었다. 레이아웃은 %d 개다."
                                 % (name, n, want))


class ReadmeMatchesCode(unittest.TestCase):
    """README 가 코드·근거와 어긋나지 않는지 본다.

    README 의 그림 목록이 보고서가 실제로 쓰는 11 장과 달랐다. 보고서에 안 들어가는 그림
    다섯 장을 보고서의 그림인 양 적어 두고, 들어가는 일곱 장은 빠져 있었다. 그리고 우리가
    철회한 "Ullmann" 이 본문에 그대로 남아 있었다.
    """

    def setUp(self):
        self.doc = (SKILL.parent / "README.md").read_text(encoding="utf-8")
        self.ev = json.loads(
            (SKILL.parent / "report" / "vortioxetine_evidence.json").read_text(encoding="utf-8"))

    def _report_figures(self):
        used = [b[1] for sid in L.SECTIONS for b in L.LAYOUT[sid] if b[0] == "fig"]
        return [self.ev["figures"][k]["file"] for k in used]

    def test_readme_lists_every_figure_the_report_uses(self):
        for path in self._report_figures():
            self.assertIn("`%s`" % path, self.doc,
                          "보고서가 쓰는 그림 %s 가 README 에 없다" % path)

    def test_readme_does_not_use_retracted_wording(self):
        """계산으로 철회한 말이 README 에 되살아나지 않아야 한다."""
        for phrase in L.rules_from(self.ev)["forbidden_phrases"]:
            self.assertNotIn(phrase, self.doc,
                             "README 에 철회한 표현 '%s' 가 있다" % phrase)

    def test_readme_tables_are_not_broken_by_blank_lines(self):
        """표 한가운데 빈 줄이 있으면 마크다운이 거기서 표를 끊는다."""
        lines = self.doc.split("\n")
        for i in range(1, len(lines) - 1):
            if lines[i].startswith("|") and not lines[i - 1].strip():
                nxt = lines[i + 1] if i + 1 < len(lines) else ""
                self.assertTrue(
                    nxt.startswith("|-") or nxt.startswith("|:") or "---" in nxt,
                    "%d행에서 표가 끊긴다. 바로 위가 빈 줄인데 머리글 줄이 아니다: %s"
                    % (i + 1, lines[i][:60]))


class DocsPointAtRealFiles(unittest.TestCase):
    """문서가 가리키는 파일이 실제로 있는지 본다.

    SETUP.md 가 `scripts/check_solar.py` 라고 적어 두었는데 실제로는 skill/scripts 아래에
    있었고, patches/ 를 skill/patches/ 로 옮긴 뒤에도 옛 경로를 가리켰다. 없는 근거 파일
    이름(`..._v3.json`)과 없는 폴더(`harnessA_v3/`)도 명령 예시에 남아 있었다.

    그리고 SETUP.md 안에 BEL(0x07) 문자가 둘 있었다. 어딘가에서 `D:\\ai_...` 를 쓰며 `\\a` 가
    이스케이프로 해석된 것이다. 경로가 `D:<BEL>i_organic_synthesis` 가 되어 그대로 붙여
    넣으면 실패한다. 눈으로는 보이지 않는다.
    """

    DOCS = ("README.md", "SETUP.md", "report/README.md")
    # PowerShell 예시는 역슬래시를 쓴다. 원래 틀렸던 것이 바로 그 형태(`scripts\check_solar.py`)
    # 였으므로 두 모양을 다 본다.
    PATH_RE = re.compile(
        r"((?:skill|report|results|scripts)[/\\][A-Za-z0-9_./\\-]+"
        r"\.(?:py|json|sh|ps1|md|png|txt|patch))")

    def test_no_control_characters(self):
        for name in self.DOCS:
            raw = (SKILL.parent / name).read_text(encoding="utf-8")
            for ch in "\x00\x07\x08\x0b\x0c\x1b":
                self.assertNotIn(ch, raw,
                                 "%s 에 제어문자 %r 가 있다. 경로가 깨져 있다." % (name, ch))

    def test_every_repo_path_exists(self):
        for name in self.DOCS:
            raw = (SKILL.parent / name).read_text(encoding="utf-8")
            for p in sorted(set(self.PATH_RE.findall(raw))):
                if "<" in p or "*" in p:
                    continue
                if "저장소" in raw[max(0, raw.index(p) - 60):raw.index(p)]:
                    continue        # 남의 저장소 안의 파일이라고 밝힌 것
                self.assertTrue((SKILL.parent / p.replace("\\", "/")).exists(),
                                "%s 가 %s 를 가리키는데 그런 파일이 없다" % (name, p))


class AssignmentRequirements(unittest.TestCase):
    """ASSIGNMENT.md 가 명시적으로 요구한 것이 실제로 들어 있는지 본다.

    이것들은 "있으면 좋은 것" 이 아니라 과제 안내가 못 박은 것이다. 레이아웃을 손보다가
    조용히 빠지면 채점에서 바로 깎인다. 2026-12-18 대조에서 두 개가 빠져 있었다:
    CPK 그림이 한 장도 안 들어갔고(안내 3-3 "반드시 CPK 모드로 볼 것"), 형식전하 검산이
    모델에게 가는 글 어디에도 없었다(안내 2-1 "자가 검증 단계로 넣을 것").
    """

    def _evidence(self):
        return json.loads(
            (SKILL.parent / "report" / "vortioxetine_evidence.json").read_text(encoding="utf-8"))

    def test_cpk_figure_is_in_the_report(self):
        """안내 3-3: 접근성은 반드시 CPK 로 본다."""
        ev = self._evidence()
        figs = [b[1] for sid in L.SECTIONS for b in L.LAYOUT[sid] if b[0] == "fig"]
        caps = " ".join(ev["figures"][f]["caption"] for f in figs)
        self.assertIn("CPK", caps,
                      "보고서 그림 중 CPK 로 그린 것이 없다. 과제 안내 3-3 이 "
                      "'반드시 CPK 모드로 볼 것' 이라고 못 박았다.")

    def test_charge_balance_check_reaches_the_writer(self):
        """안내 2-1: 형식전하 합 검산을 자가 검증 단계로 넣는다."""
        ev = self._evidence()
        prompt = G.build_system_prompt(ev)
        self.assertIn("형식전하 합", prompt,
                      "형식전하 합 검산 지시가 모델에게 가는 글에 없다. "
                      "Solar Pro 4 가 제일 틀리기 쉬운 부분이다.")

    def test_boiling_point_comparison_is_demanded(self):
        """안내 3-4: 반응 온도와 용매 끓는점을 비교한다."""
        briefs = json.dumps(self._evidence()["layout_briefs"], ensure_ascii=False)
        self.assertIn("끓는점", briefs)

    def test_failures_are_reported_not_hidden(self):
        """안내 2-4: 실패는 숨기지 않고 왜 실패했는지 쓴다."""
        tables = [b[1] for sid in L.SECTIONS for b in L.LAYOUT[sid] if b[0] == "table"]
        self.assertIn("failures", tables, "실패 사례 표가 레이아웃에 없다")

if __name__ == "__main__":
    unittest.main()
