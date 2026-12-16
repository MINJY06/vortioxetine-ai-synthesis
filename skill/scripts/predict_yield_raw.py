"""Run USPTO Yield-BERT in the WSL yields environment, without inventing scaling."""
import argparse
import json
from pathlib import Path

from rxnfp.models import SmilesClassificationModel


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    model_path = root / "external/rxn_yields/trained_models/uspto/uspto_gram_random_test_epochs_2_pretrained/checkpoint-19762-epoch-2"
    reactions = [line.strip() for line in Path(args.input).read_text(encoding="utf-8").splitlines() if line.strip()]
    if not reactions:
        raise ValueError("No reactions supplied")
    output = Path(args.output)
    if output.exists():
        raise FileExistsError(str(output))
    model = SmilesClassificationModel("bert", str(model_path), num_labels=1, args={"regression": True, "use_multiprocessing": False, "process_count": 1, "silent": True, "wandb_project": None}, use_cuda=False)
    predictions = model.predict(reactions)[0]
    if len(predictions) != len(reactions):
        raise ValueError("Prediction count mismatch")
    result = {
        "model": "rxn_yields USPTO gram checkpoint-19762-epoch-2",
        "model_path": str(model_path),
        "status": "raw_inference_only",
        "scale": "standardized_training_label; inverse scaling not yet verified",
        "limitation": "Training code uses (yield-mean)/std. Raw values are NOT fractions or percentages. Matching training statistics are required. Conditions omitted from input may affect applicability.",
        "normalization_source": "external/rxn_yields/training_scripts/launch_uspto_training.py",
        "predictions": [{"reaction_smiles": r, "raw_prediction": float(p), "yield_percent": None} for r, p in zip(reactions, predictions)],
    }
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Saved raw predictions; yield percentages withheld pending calibration.")


if __name__ == "__main__":
    main()
