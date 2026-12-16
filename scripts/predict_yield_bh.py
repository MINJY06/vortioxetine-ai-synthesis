"""
Buchwald-Hartwig 체크포인트로 수율 예측 + 보정(%)까지 수행.

predict_yield_raw.py 와의 차이:
  - 그쪽은 USPTO 체크포인트이고 학습 데이터가 로컬에 없어 mean/std 복원이 불가 -> 원시값만 보고.
  - 이쪽은 Dreher-Doyle 엑셀이 로컬에 있어 train 구간 mean/std를 복원할 수 있으므로 %로 역변환한다.
"""
import argparse, json, os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def resolve_checkpoint(split_dir: Path) -> Path:
    if (split_dir / "config.json").is_file():
        return split_dir
    cands = sorted(split_dir.glob("checkpoint-*"),
                   key=lambda p: int(str(p.name).split("epoch-")[-1]) if "epoch-" in str(p.name) else 0)
    if not cands:
        raise FileNotFoundError(f"체크포인트를 찾을 수 없음: {split_dir}")
    return cands[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split-dir", required=True, help="예: external/rxn_yields/trained_models/buchwald_hartwig/FullCV_01_split_2768")
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--calibration", required=True, help="bh_calibration.json (train_mean/train_std 포함)")
    ap.add_argument("--label", default="")
    ap.add_argument("--no-gatekeeper", action="store_true",
                    help="적용범위 자동 검사를 끈다(권장하지 않음)")
    args = ap.parse_args()

    out = Path(args.output)
    if out.exists():
        raise FileExistsError(f"기존 결과를 덮어쓰지 않음: {out}")

    calib = json.loads(Path(args.calibration).read_text(encoding="utf-8"))
    mean, std = float(calib["train_mean"]), float(calib["train_std"])

    ckpt = resolve_checkpoint(Path(args.split_dir).resolve())
    rxns = [l.strip() for l in Path(args.input).read_text(encoding="utf-8").splitlines() if l.strip()]
    if not rxns:
        raise ValueError("입력 반응이 없음")

    from rxnfp.models import SmilesClassificationModel
    model = SmilesClassificationModel(
        "bert", str(ckpt), num_labels=1,
        args={"regression": True, "use_multiprocessing": False, "process_count": 1,
              "silent": True, "wandb_project": None},
        use_cuda=False)
    raw = model.predict(rxns)[0]
    if len(raw) != len(rxns):
        raise ValueError("예측 개수 불일치")

    # 적용범위 자동 검사: 차단된 반응은 수율 %를 비워서 내보낸다.
    # 교수님 표현대로 "계산은 되었으나 신뢰할 수 없음"을 데이터 구조로 강제한다.
    gate = None
    if not args.no_gatekeeper:
        import sys as _sys
        _sys.path.insert(0, str(Path(__file__).resolve().parent))
        from yield_gatekeeper import YieldGatekeeper
        gate = YieldGatekeeper()

    preds = []
    for r, p in zip(rxns, raw):
        pct = float(p) * std + mean
        item = {"reaction_smiles": r, "raw_prediction": float(p)}
        if gate is None:
            item["yield_percent"] = pct
        else:
            v = gate.check(r)
            item["applicability"] = {"verdict": v["verdict"], "reasons": v["reasons"]}
            if v["verdict"] == "PASS":
                item["yield_percent"] = pct
            else:
                item["yield_percent"] = None
                item["yield_percent_withheld"] = pct
                item["withheld_note"] = "적용범위 밖이므로 예측 수율로 보고하지 않음"
        preds.append(item)
    n_blocked = sum(1 for x in preds if x.get("applicability", {}).get("verdict") == "BLOCK")

    out.write_text(json.dumps({
        "label": args.label,
        "checkpoint": os.path.relpath(str(ckpt), str(ROOT)).replace("\\", "/"),
        "calibration": {"train_mean": mean, "train_std": std,
                        "formula": "yield_percent = raw * std + mean"},
        "n": len(preds),
        "gatekeeper": {"enabled": gate is not None,
                       "blocked": n_blocked,
                       "passed": len(preds) - n_blocked},
        "predictions": preds,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"saved {len(preds)} predictions -> {out}  "
          f"(적용범위 통과 {len(preds)-n_blocked} / 차단 {n_blocked})")


if __name__ == "__main__":
    main()
