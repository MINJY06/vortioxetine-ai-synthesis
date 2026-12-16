"""Run real, bounded retrosynthesis searches; preserve raw routes and failures."""
import argparse
import hashlib
import importlib.metadata
import json
import random
import subprocess
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from rdkit import Chem
from rdkit.Chem import Draw, rdMolDescriptors
from aizynthfinder.aizynthfinder import AiZynthFinder

ROOT = Path(__file__).resolve().parents[2]


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=30)
    parser.add_argument("--seconds", type=int, default=120)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--candidates", default="skill/inputs/candidates.json")
    args = parser.parse_args()
    if args.iterations < 1 or args.seconds < 1:
        parser.error("Search limits must be positive")
    run = ROOT / "results" / datetime.now(timezone.utc).strftime("screen_%Y%m%dT%H%M%S%fZ")
    run.mkdir(parents=True, exist_ok=False)
    config = ROOT / "models/aizynthfinder/config.yml"
    candidates_path = ROOT / args.candidates
    if not candidates_path.is_file():
        parser.error(f"Candidate file not found: {candidates_path}")
    candidates = json.loads(candidates_path.read_text(encoding="utf-8"))
    commit = subprocess.run(["git", "-C", str(ROOT / "external/aizynthfinder"), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    save(run / "manifest.json", {"created_utc": datetime.now(timezone.utc).isoformat(), "model": "AiZynthFinder", "version": importlib.metadata.version("aizynthfinder"), "commit": commit, "settings": vars(args), "config_sha256": hashlib.sha256(config.read_bytes()).hexdigest(), "stock": "zinc", "expansion": "uspto", "filter": "uspto", "candidates_file": args.candidates, "candidates_sha256": hashlib.sha256(candidates_path.read_bytes()).hexdigest(), "note": "Solved means stock-connected, not experimentally validated. Seed does not guarantee bitwise reproducibility."})
    summary = []
    for candidate in candidates:
        start = time.monotonic()
        result = dict(candidate)
        try:
            random.seed(args.seed)
            np.random.seed(args.seed)
            mol = Chem.MolFromSmiles(candidate["smiles"])
            if mol is None:
                raise ValueError("Invalid SMILES")
            result["canonical_smiles"] = Chem.MolToSmiles(mol)
            result["formula"] = rdMolDescriptors.CalcMolFormula(mol)
            Draw.MolToFile(mol, str(run / (candidate["id"] + "_structure.png")), size=(800, 500))
            finder = AiZynthFinder(configfile=str(config))
            finder.stock.select("zinc")
            finder.expansion_policy.select("uspto")
            finder.filter_policy.select("uspto")
            finder.config.search.iteration_limit = args.iterations
            finder.config.search.time_limit = args.seconds
            finder.config.search.return_first = False
            finder.target_smiles = result["canonical_smiles"]
            finder.tree_search()
            finder.build_routes()
            routes = []
            for index, tree in enumerate(finder.routes.reaction_trees):
                routes.append({"rank": index + 1, "is_solved": bool(tree.is_solved), "reaction_count": sum(1 for _ in tree.reactions()), "tree": tree.to_dict(include_metadata=True)})
            save(run / (candidate["id"] + "_routes.json"), routes)
            result.update(status="success", route_count=len(routes), solved_count=sum(r["is_solved"] for r in routes), reaction_counts=[r["reaction_count"] for r in routes])
        except Exception as exc:
            result.update(status="failed", error_type=type(exc).__name__, error=str(exc))
            (run / (candidate["id"] + "_error.txt")).write_text(traceback.format_exc(), encoding="utf-8")
        result["elapsed_seconds"] = round(time.monotonic() - start, 2)
        summary.append(result)
        save(run / "summary.json", summary)
        print(json.dumps(result, ensure_ascii=True), flush=True)
    print("OUTPUT=" + str(run), flush=True)
    if any(item["status"] == "failed" for item in summary):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
