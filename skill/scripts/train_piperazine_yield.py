# -*- coding: utf-8 -*-
"""피페라진 반응만 모아 전용 수율 모델을 학습하고 성능을 잰다.

왜 하는가:
  Buchwald-Hartwig 체크포인트는 아민이 4-메틸아닐린 하나뿐이라 피페라진을 차단한다.
  USPTO gram 체크포인트는 범위는 넓지만 R² 0.105 로 부정확하다.
  "범위를 피페라진으로 좁히면 정확해지는가"를 실제로 재서 확인한다.

방법:
  USPTO 수율 데이터에서 피페라진이 들어간 반응만 추린다. 데이터가 원래 들고 있는
  train/test 분할을 그대로 쓴다(누수 방지). DRFP 지문 + XGBoost 로 학습한다.
  비교 대상은 같은 test 집합에서 잰 (a) 평균값 예측, (b) 일반 USPTO 모델 R² 0.105.
"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "external/drfp/data"
PIPERAZINE = ["C1CNCCN1", "N1CCNCC1"]          # 피페라진 고리의 두 가지 표기


FILES = {"gram": "uspto_yields_above.csv", "milligram": "uspto_yields_below.csv"}


def load(scale):
    names = list(FILES) if scale == "both" else [scale]
    parts = []
    for n in names:
        d = pd.read_csv(DATA / FILES[n])
        d = d[d["rxn"].str.contains("|".join(PIPERAZINE), regex=True, na=False)].copy()
        d["scale"] = n
        parts.append(d)
    return pd.concat(parts, ignore_index=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", default="gram", choices=["gram", "milligram", "both"])
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    out = Path(args.output)
    if out.exists():
        raise FileExistsError("기존 결과를 덮어쓰지 않음: %s" % out)

    d = load(args.scale)
    tr, te = d[d.split == "train"], d[d.split == "test"]
    print("피페라진 반응 %d건 (train %d / test %d)" % (len(d), len(tr), len(te)))
    if len(te) < 50:
        raise ValueError("test 표본이 너무 적어 성능을 신뢰할 수 없다")

    from drfp import DrfpEncoder
    t0 = time.time()
    X_tr = np.asarray(DrfpEncoder.encode(list(tr["rxn"]), n_folded_length=2048), dtype=np.float32)
    X_te = np.asarray(DrfpEncoder.encode(list(te["rxn"]), n_folded_length=2048), dtype=np.float32)
    print("DRFP 지문 생성 %.1f초" % (time.time() - t0))

    y_tr = tr["yield"].to_numpy(dtype=float)
    y_te = te["yield"].to_numpy(dtype=float)

    # sklearn 래퍼 대신 네이티브 API 를 쓴다(이 환경에 sklearn 이 없다)
    import xgboost as xgb
    dtr, dte = xgb.DMatrix(X_tr, label=y_tr), xgb.DMatrix(X_te)
    params = {"objective": "reg:squarederror", "eta": 0.01, "max_depth": 12,
              "min_child_weight": 6, "colsample_bytree": 0.6, "subsample": 0.8,
              "seed": 42, "nthread": 8}
    booster = xgb.train(params, dtr, num_boost_round=999)
    pred = booster.predict(dte)

    def score(p):
        ss_res = float(((y_te - p) ** 2).sum())
        ss_tot = float(((y_te - y_te.mean()) ** 2).sum())
        return (1 - ss_res / ss_tot, float(np.abs(y_te - p).mean()),
                float((np.abs(y_te - p) > 20).mean() * 100))

    r2, mae, off20 = score(pred)
    b_r2, b_mae, b_off = score(np.full_like(y_te, y_tr.mean()))

    print()
    print("  피페라진 전용 모델   R² %+.4f  MAE %5.2f %%p  20%%p초과 %4.1f %%" % (r2, mae, off20))
    print("  (비교) 평균값만 예측  R² %+.4f  MAE %5.2f %%p  20%%p초과 %4.1f %%" % (b_r2, b_mae, b_off))
    print("  (비교) 일반 USPTO 모델 R² +0.1048  MAE 15.85 %p  20%p초과 32.3 %")

    res = {
        "question": "수율 모델의 적용범위를 피페라진으로 좁히면 정확해지는가",
        "method": "USPTO %s 수율 데이터에서 피페라진 포함 반응만 추출, 원 데이터의 train/test 분할 유지, DRFP(2048) + XGBoost" % args.scale,
        "n_total": int(len(d)), "n_train": int(len(tr)), "n_test": int(len(te)),
        "piperazine_specific_model": {"r2": r2, "mae_percentage_points": mae,
                                      "off_by_over_20pp_percent": off20},
        "baseline_predict_train_mean": {"r2": b_r2, "mae_percentage_points": b_mae,
                                        "off_by_over_20pp_percent": b_off},
        "general_uspto_model": {"r2": 0.10481049452309366, "mae_percentage_points": 15.848900015439126,
                                "off_by_over_20pp_percent": 32.266666666666666,
                                "source": "results/yield_uspto_20261216/uspto_gram_validation.json"},
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n저장:", out)


if __name__ == "__main__":
    main()
