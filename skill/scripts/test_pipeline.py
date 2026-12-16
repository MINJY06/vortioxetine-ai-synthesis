import tempfile
import unittest
from pathlib import Path

from docx import Document
from build_evidence import canonical_reaction, forward_steps
from generate_report import SECTIONS, render_docx, validate_report


class PipelineTests(unittest.TestCase):
    def report(self):
        return {"title": "TEST FIXTURE", "sections": [{"id": key, "heading": key, "paragraphs": ["Test fixture, not a submitted report."]} for key in SECTIONS]}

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

    def test_docx_preserves_missing_yield(self):
        report = validate_report(self.report())
        with tempfile.TemporaryDirectory() as folder:
            from PIL import Image
            image = Path(folder) / "fixture.png"
            Image.new("RGB", (30, 30), "white").save(image)
            evidence = {"steps": [{"id": "S01", "figure": str(image), "conditions": [], "temperature": None, "yield": {"raw_prediction": 0.18, "yield_percent": None}}]}
            path = Path(folder) / "fixture.docx"
            render_docx(report, evidence, path)
            doc = Document(path)
            self.assertEqual(len(doc.tables), 1)
            row = doc.tables[0].rows[1]
            self.assertEqual(row.cells[2].text, "미제공")
            self.assertEqual(row.cells[3].text, "역표준화 미검증")
            self.assertNotIn("18%", " ".join(c.text for c in row.cells))
            self.assertEqual(len([p for p in doc.paragraphs if p.style.name == "Heading 1"]), 10)


if __name__ == "__main__":
    unittest.main()
