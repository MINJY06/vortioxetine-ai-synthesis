"""
BH 체크포인트 10개(FullCV_01~10) 앙상블.

목적: YieldBERT는 '모름'을 출력할 수 없다. 대신 서로 다른 분할로 학습된
      10개 모델에 같은 반응을 물어, 답이 갈리는 정도(표준편차)를 불확실성 대용으로 쓴다.
      적용범위 안에서는 좁고, 밖에서는 넓어질 것으로 기대한다.

주의: 분할마다 train 구간이 다르므로 역변환 상수(mean/std)도 분할별로 적용해야 한다.
"""
import argparse, json, statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "external/rxn_yields/trained_models/buchwald_hartwig"


def resolve(split_dir: Path) -> Path:
    if (split_dir / "config.json").is_file():
        return split_dir
    c = sorted(split_dir.glob("checkpoint-*"))
    if not c:
        raise FileNotFoundError(str(split_dir))
    return c[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", nargs="+", required=True, help="name=path 형식")
    ap.add_argument("--calibration-all", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    out = Path(args.output)
    if out.exists():
        raise FileExistsError(f"기존 결과를 덮어쓰지 않음: {out}")

    calib = json.loads(Path(args.calibration_all).read_text(encoding="utf-8"))
    sets = {}
    for spec in args.inputs:
        name, path = spec.split("=", 1)
        sets[name] = [l.strip() for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]

    from rxnfp.models import SmilesClassificationModel

    per_ckpt = {}
    for i in range(1, 11):
        sheet = f"FullCV_{i:02d}"
        ckpt = resolve(MODELS / f"{sheet}_split_2768")
        mean, std = calib[sheet]["train_mean"], calib[sheet]["train_std"]
        model = SmilesClassificationModel(
            "bert", str(ckpt), num_labels=1,
            args={"regression": True, "use_multiprocessing": False,
                  "process_count": 1, "silent": True, "wandb_project": None},
            use_cuda=False)
        per_ckpt[sheet] = {}
        for name, rxns in sets.items():
            raw = model.predict(rxns)[0]
            per_ckpt[sheet][name] = [float(p) * std + mean for p in raw]
        del model
        print(f"{sheet} done", flush=True)

    # 반응별 앙상블 통계
    summary = {}
    for name, rxns in sets.items():
        rows = []
        for j, r in enumerate(rxns):
            vals = [per_ckpt[f"FullCV_{i:02d}"][name][j] for i in range(1, 11)]
            rows.append({"reaction_smiles": r,
                         "values": vals,
                         "mean": st.mean(vals),
                         "stdev": st.stdev(vals),
                         "min": min(vals), "max": max(vals),
                         "spread": max(vals) - min(vals)})
        summary[name] = {
            "n": len(rows),
            "median_stdev": st.median([x["stdev"] for x in rows]),
            "median_spread": st.median([x["spread"] for x in rows]),
            "rows": rows,
        }

    out.write_text(json.dumps({
        "checkpoints": [f"FullCV_{i:02d}_split_2768" for i in range(1, 11)],
        "note": "분할별 train mean/std로 각각 역변환 후 비교",
        "summary": {k: {kk: vv for kk, vv in v.items() if kk != "rows"} for k, v in summary.items()},
        "detail": summary,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== 앙상블 요약 ===")
    for k, v in summary.items():
        print(f"  {k:16s} n={v['n']:4d}  체크포인트간 표준편차 중앙값={v['median_stdev']:6.2f}%p  폭 중앙값={v['median_spread']:6.2f}%p")


if __name__ == "__main__":
    main()
