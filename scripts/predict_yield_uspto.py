# -*- coding: utf-8 -*-
"""USPTO(gram) 체크포인트로 수율 예측 + 자체 성능 측정.

Buchwald-Hartwig 체크포인트는 아민이 4-메틸아닐린 한 종류뿐이라 피페라진 반응을
적용범위 밖으로 차단했다. USPTO 체크포인트는 학습 데이터에 피페라진 반응이
6,032건 들어 있어 적용범위 안이다. 다만 특허 보고 수율이라 라벨이 지저분하다.

따라서 예측값을 쓰기 전에 '이 모델이 얼마나 맞히는지'를 먼저 측정한다.
보정: yield% = raw * train_std + train_mean   (학습 코드와 동일한 표준화 역산)
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

try:            # WSL yields 환경은 Python 3.6이라 reconfigure가 없다
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "external" / "drfp" / "data" / "uspto_yields_above.csv"   # above = gram scale
CKPT = (ROOT / "external" / "rxn_yields" / "trained_models" / "uspto"
        / "uspto_gram_random_test_epochs_2_pretrained" / "checkpoint-19762-epoch-2")

BINAP = ("C1=CC=C(P(C2=CC=CC=C2)C2=C(C3=C(P(C4=CC=CC=C4)C4=CC=CC=C4)C=CC4=C3C=CC=C4)"
         "C3=C(C=CC=C3)C=C2)C=C1")
PDDBA2 = "O=C(C=Cc1ccccc1)C=Cc1ccccc1.[Pd]"
INTM = "Cc1ccc(Sc2ccccc2Br)c(C)c1"
VOR = "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1"

TARGETS = [
    ("2단계 C-N, ASKCOS 1위 조건 전체",
     f"C1CNCCN1.{INTM}.CC(C)(C)[O-].[Na+].Cc1ccccc1.{BINAP}.{PDDBA2}>>{VOR}", None),
    ("2단계 C-N, 반응물만 (조건 없음)",
     f"C1CNCCN1.{INTM}>>{VOR}", None),
    ("1단계 C-S, ASKCOS 1위 조건",
     "Sc1ccccc1Br.Cc1ccc(I)c(C)c1.[K+].[OH-].[Cu]>>Cc1ccc(Sc2ccccc2Br)c(C)c1", None),
    ("대조군: USPTO test에 있는 유사 반응 (피페라진 + 아릴 브로마이드)",
     "C1CNCCN1.CC(C)(C)[O-].[Na+].CC(C)(C)c1ccc(Br)cc1.Cc1ccccc1."
     "Cc1ccccc1P(c1ccccc1C)c1ccccc1C.Cc1ccccc1P(c1ccccc1C)c1ccccc1C.[Cl-].[Cl-].[Pd+2]"
     ">>CC(C)(C)c1ccc(N2CCNCC2)cc1", 48.1),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-test", type=int, default=1500, help="성능 측정에 쓸 test 표본 수")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    out = Path(args.output)
    if out.exists():
        raise FileExistsError(f"기존 결과를 덮어쓰지 않음: {out}")

    df = pd.read_csv(DATA)
    tr = df[df.split == "train"]
    mean, std = float(tr["yield"].mean()), float(tr["yield"].std())
    print(f"보정값 복원: train 평균 {mean:.6f}  표준편차 {std:.6f}  (n={len(tr)})")

    te = df[df.split == "test"].sample(n=min(args.n_test, (df.split == "test").sum()),
                                       random_state=42)
    print(f"test 표본 {len(te)}건으로 성능 측정")

    from rxnfp.models import SmilesClassificationModel
    model = SmilesClassificationModel(
        "bert", str(CKPT), num_labels=1,
        args={"regression": True, "use_multiprocessing": False, "process_count": 1,
              "silent": True, "wandb_project": None},
        use_cuda=False)

    raw = np.asarray(model.predict(list(te["rxn"]))[0], dtype=float)
    pred = raw * std + mean
    truth = te["yield"].to_numpy(dtype=float)

    ss_res = float(((truth - pred) ** 2).sum())
    ss_tot = float(((truth - truth.mean()) ** 2).sum())
    r2 = 1.0 - ss_res / ss_tot
    mae = float(np.abs(truth - pred).mean())
    off20 = float((np.abs(truth - pred) > 20).mean() * 100)
    print(f"  R2  {r2:.4f}")
    print(f"  MAE {mae:.2f} %p")
    print(f"  20 %p 넘게 빗나간 비율 {off20:.1f} %")

    t_raw = np.asarray(model.predict([t[1] for t in TARGETS])[0], dtype=float)
    t_pred = t_raw * std + mean
    targets = []
    print("\n보티옥세틴 경로 예측:")
    for (label, rxn, gt), r, p in zip(TARGETS, t_raw, t_pred):
        targets.append({"label": label, "reaction_smiles": rxn, "raw": float(r),
                        "yield_percent": float(p), "ground_truth": gt})
        extra = f"   (실제 {gt} %)" if gt is not None else ""
        print(f"  {label}: {p:.1f} %{extra}")

    out.write_text(json.dumps({
        "checkpoint": str(CKPT.relative_to(ROOT)).replace("\\", "/"),
        "shipped_eval_r2": 0.11658362440393955,
        "calibration": {"train_mean": mean, "train_std": std, "n_train": int(len(tr)),
                        "formula": "yield_percent = raw * std + mean"},
        "test_performance": {"n": int(len(te)), "r2": r2, "mae_percentage_points": mae,
                             "off_by_over_20pp_percent": off20},
        "targets": targets,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n저장:", out)


if __name__ == "__main__":
    main()
