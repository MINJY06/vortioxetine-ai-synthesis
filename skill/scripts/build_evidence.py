"""Build a source-linked evidence bundle, without authoring the final report."""
import argparse
import csv
import json
from pathlib import Path

from rdkit import Chem
from rdkit.Chem import Draw, rdChemReactions

ROOT = Path(__file__).resolve().parents[2]
SKILL = Path(__file__).resolve().parents[1]   # 스킬 폴더(자기 자신)


def forward_steps(node):
    steps = []
    for reaction in node.get("children", []):
        children = reaction.get("children", [])
        for child in children:
            steps.extend(forward_steps(child))
        steps.append({"reactants": [c["smiles"] for c in children], "product": node["smiles"], "model_metadata": reaction.get("metadata", {})})
    return steps


def canonical_reaction(text):
    left, right = text.split(">>")
    def side(value):
        molecules = [Chem.MolFromSmiles(s) for s in value.split(".")]
        if any(m is None for m in molecules):
            raise ValueError("Invalid reaction SMILES")
        return ".".join(sorted(Chem.MolToSmiles(m) for m in molecules))
    return side(left) + ">>" + side(right)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--rank", type=int, default=1)
    args = parser.parse_args()
    routes = json.loads((args.run / (args.target + "_routes.json")).read_text(encoding="utf-8"))
    route = next(r for r in routes if r["rank"] == args.rank)
    target = next(c for c in json.loads((SKILL / "inputs/candidates.json").read_text(encoding="utf-8")) if c["id"] == args.target)
    conditions = {}
    last = None
    with (args.run / "parrot_conditions.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["rxn_smiles"]:
                last = canonical_reaction(row["rxn_smiles"])
            if last is None:
                raise ValueError("Condition row lacks reaction identity")
            conditions.setdefault(last, []).append(row)
    yields = json.loads((args.run / "yield_raw.json").read_text(encoding="utf-8"))
    yield_index = {canonical_reaction(p["reaction_smiles"]): p for p in yields["predictions"]}
    figures = args.run / (args.target + "_figures")
    figures.mkdir(exist_ok=True)
    steps = forward_steps(route["tree"])
    for index, step in enumerate(steps, 1):
        step["id"] = "S%02d" % index
        text = ".".join(step["reactants"]) + ">>" + step["product"]
        step["reaction_smiles"] = text
        key = canonical_reaction(text)
        step["conditions"] = conditions.get(key, [])
        step["condition_status"] = "predicted" if step["conditions"] else "not_run"
        step["temperature"] = None
        step["temperature_reason"] = "Parrot inference config uses use_temperature=false"
        step["yield"] = yield_index.get(key, {"yield_percent": None, "status": "not_run"})
        reaction = rdChemReactions.ReactionFromSmarts(text, useSmiles=True)
        image = Draw.ReactionToImage(reaction, subImgSize=(450, 300))
        image_path = figures / (step["id"] + ".png")
        image.save(image_path)
        step["figure"] = str(image_path.resolve())
    references = ROOT / "skill" / "references" / (args.target + ".json")
    bundle = {"target": target, "route_rank": args.rank, "is_stock_connected": route["is_solved"], "steps": steps, "raw_route_file": str((args.run / (args.target + "_routes.json")).resolve()), "model_manifest": json.loads((args.run / "manifest.json").read_text(encoding="utf-8")), "yield_scale_warning": yields["limitation"], "references": json.loads(references.read_text(encoding="utf-8")) if references.exists() else {"status": "not_verified"}, "limitations": ["Stock-connected route is not proof of synthetic feasibility.", "Parrot scores are ranking scores, not yield or calibrated probability.", "Blank predicted reagent slots do not prove that no additional reagents are needed.", "Yield percentages are withheld pending inverse scaling verification.", "One target cannot establish general model accuracy."]}
    path = args.run / (args.target + "_evidence.json")
    path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    print(str(path))


if __name__ == "__main__":
    main()
