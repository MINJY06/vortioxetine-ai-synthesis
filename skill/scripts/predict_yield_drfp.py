"""
DRFP(차분 반응 지문) + XGBoost 로 수율 예측.

YieldBERT와의 결정적 차이 (보고서에 반드시 명시):
  - 출력 스케일: DRFP 모델의 학습 타깃 y는 Dreher-Doyle 'Output'(= % 원값)이다.
    표준화를 하지 않았으므로 출력이 곧 %다. 역변환이 필요 없다.
    (external/drfp/scripts/encoding/encode_buchwald_hartwig_reactions.py: y = data.labels)
  - 학습 범위: 배포된 buchwald-hartwig-xgb-model.json 은 split=3955, 즉
    FullCV_01 시트 '전체'로 학습되었다(10%만 validation 분리).
    따라서 YieldBERT가 test로 쓰는 2768행 이후 구간도 DRFP는 이미 학습했다.
    -> 같은 대조군에서 두 모델의 정확도를 직접 비교하면 DRFP가 부당하게 유리하다.
    (external/drfp/scripts/training/save_bh_yield_pred_model.py: load_data(..., split=3955))
  - 적용범위: 학습 데이터가 Buchwald-Hartwig 단일 반응군이므로 YieldBERT BH 체크포인트와 동일하게 좁다.
    USPTO 같은 범용 사전학습 모델은 배포되어 있지 않다.
"""
import argparse, json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "external/drfp/models/buchwald-hartwig-xgb-model.json"
# 학습 시 인코딩 파라미터와 반드시 일치해야 함
ENC = {"n_folded_length": 2048, "radius": 3, "rings": True}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--label", default="")
    ap.add_argument("--in-training-set", action="store_true",
                    help="입력이 DRFP 학습 범위(FullCV_01 전체)에 포함됨을 결과에 기록")
    args = ap.parse_args()

    out = Path(args.output)
    if out.exists():
        raise FileExistsError(f"기존 결과를 덮어쓰지 않음: {out}")

    rxns = [l.strip() for l in Path(args.input).read_text(encoding="utf-8").splitlines() if l.strip()]
    if not rxns:
        raise ValueError("입력 반응이 없음")

    from drfp import DrfpEncoder
    import xgboost as xgb

    fps = DrfpEncoder.encode(np.array(rxns), **ENC)
    X = np.asarray(fps, dtype=np.float32)

    # sklearn 의존을 피하려고 네이티브 Booster API 사용 (XGBRegressor는 sklearn 필요)
    booster = xgb.Booster()
    booster.load_model(str(MODEL))
    preds = booster.predict(xgb.DMatrix(X))

    out.write_text(json.dumps({
        "label": args.label,
        "model": "DRFP + XGBoost (buchwald-hartwig-xgb-model.json)",
        "encoding": ENC,
        "scale": "출력이 곧 수율 %(학습 타깃이 비표준화 Output). 역변환 불필요.",
        "training_scope": "Dreher-Doyle FullCV_01 전체 3955건 (10% validation 분리)",
        "leakage_warning": bool(args.in_training_set),
        "n": len(rxns),
        "predictions": [{"reaction_smiles": r, "yield_percent": float(p)}
                        for r, p in zip(rxns, preds)],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"saved {len(rxns)} DRFP predictions -> {out}")


if __name__ == "__main__":
    main()
