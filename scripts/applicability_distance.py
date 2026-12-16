"""
입력 공간 기반 적용범위 판정: 학습 반응과의 지문 유사도 거리.

출력 기반 방법(앙상블 분산, 모델 간 불일치)이 본 사례에서 모두 실패했으므로,
예측을 보기 '전에' 입력만으로 판정 가능한 지표를 계산한다.

지표: 질의 반응과 학습 반응 집합 사이의 최대 Tanimoto 유사도.
      학습 데이터 안에 '닮은 반응이 하나도 없으면' 그 예측은 외삽이다.
인코딩: DRFP (학습 때와 동일 파라미터) - 이진 지문이라 Tanimoto가 정의된다.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results/yield_20261215T172122Z"
XLSX = ROOT / "external/drfp/data/Dreher_and_Doyle_input_data.xlsx"
ENC = {"n_folded_length": 2048, "radius": 3, "rings": True}


def max_tanimoto(Q, T):
    """Q(질의) 각 행에 대해 T(학습) 전체와의 최대 Tanimoto."""
    Qb, Tb = Q.astype(bool), T.astype(bool)
    qn, tn = Qb.sum(1).astype(np.float64), Tb.sum(1).astype(np.float64)
    out = np.empty(len(Qb))
    for i in range(len(Qb)):
        inter = (Tb & Qb[i]).sum(1).astype(np.float64)
        union = qn[i] + tn - inter
        sim = np.divide(inter, union, out=np.zeros_like(union), where=union > 0)
        out[i] = sim.max()
    return out


def main():
    import sys
    sys.path.insert(0, str(ROOT / "external/rxn_yields"))
    from rxn_yields.data import generate_buchwald_hartwig_rxns
    from drfp import DrfpEncoder

    df = pd.read_excel(XLSX, sheet_name="FullCV_01")
    df["rxn"] = generate_buchwald_hartwig_rxns(df)
    train = list(df.iloc[:2767]["rxn"])

    in_dom = [l.strip() for l in (R / "control_subset.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    ood_meta = json.load(open(R / "ood_forced_v2.json", encoding="utf-8"))["variants"]
    ood = [v["rxn"] for v in ood_meta]

    print(f"인코딩 중: 학습 {len(train)} / 범위안 {len(in_dom)} / 범위밖 {len(ood)}", flush=True)
    enc = lambda xs: np.asarray(DrfpEncoder.encode(np.array(xs), **ENC), dtype=np.uint8)
    T, Q_in, Q_ood = enc(train), enc(in_dom), enc(ood)

    s_in, s_ood = max_tanimoto(Q_in, T), max_tanimoto(Q_ood, T)
    # 학습 집합 내부 유사도 기준선 (자기 자신 제외)
    sub = T[:: max(1, len(T) // 200)][:200]
    s_self = []
    for i in range(len(sub)):
        mask = np.ones(len(T), bool)
        hit = np.where((T == sub[i]).all(1))[0]
        mask[hit] = False
        s_self.append(max_tanimoto(sub[i:i + 1], T[mask])[0])
    s_self = np.array(s_self)

    res = {
        "metric": "학습 반응 2767건에 대한 최대 Tanimoto 유사도 (DRFP 2048bit, radius 3)",
        "train_internal_baseline": {"n": len(s_self), "median": float(np.median(s_self)),
                                    "p05": float(np.percentile(s_self, 5)), "min": float(s_self.min())},
        "in_domain": {"n": len(s_in), "median": float(np.median(s_in)),
                      "p05": float(np.percentile(s_in, 5)), "min": float(s_in.min())},
        "out_of_domain": [{"id": m["id"], "label": m["label"], "max_tanimoto": float(s)}
                          for m, s in zip(ood_meta, s_ood)],
        "in_domain_values": [float(x) for x in s_in],
        "train_internal_values": [float(x) for x in s_self],
    }
    (R / "applicability_distance.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== 학습 데이터와의 최대 유사도 (1.0 = 똑같은 반응이 있음) ===")
    print(f"  학습 집합 내부 기준선 : 중앙값 {np.median(s_self):.3f}   하위5% {np.percentile(s_self,5):.3f}")
    print(f"  적용범위 안 (n=100)   : 중앙값 {np.median(s_in):.3f}   하위5% {np.percentile(s_in,5):.3f}   최소 {s_in.min():.3f}")
    print()
    for m, s in zip(ood_meta, s_ood):
        below = (s_in < s).sum()
        print(f"  {m['id']:16s} {s:.3f}   <- 적용범위 안 100건 중 {below}건만 이보다 낮음")


if __name__ == "__main__":
    main()
