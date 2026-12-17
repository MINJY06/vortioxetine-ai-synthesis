import tempfile
import unittest
from pathlib import Path

from docx import Document
import json

import report_layout as L
from build_evidence import canonical_reaction, forward_steps
from generate_report import SECTIONS, render_docx, validate_report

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


if __name__ == "__main__":
    unittest.main()
