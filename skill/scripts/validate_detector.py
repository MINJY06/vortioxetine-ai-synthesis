"""
탐지법의 오경보율/놓침율을 독립 데이터로 실측한다.

왜 필요한가
-----------
앞선 분석(compare_detectors.py)은 임계값을 '평가에 쓴 바로 그 100건'에서 뽑았다.
같은 데이터로 기준을 정하고 같은 데이터로 채점했으므로 성능이 과대평가된다.
여기서는 기준 설정용과 평가용을 분리하고, 참값이 있는 확실한 범위 밖 데이터
(Suzuki-Miyaura: 같은 Pd 커플링 계열이지만 C-C 결합을 만드는 다른 반응)를 추가한다.

단계 1: 지문 거리 계산만 수행하고 저장한다(비용이 큰 부분).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "results/yield_20261215T172122Z"
XLSX = ROOT / "external/drfp/data/Dreher_and_Doyle_input_data.xlsx"
ENC = {"n_folded_length": 2048, "radius": 3, "rings": True}


def max_tanimoto(Q, T, chunk=256):
    Qb, Tb = Q.astype(bool), T.astype(bool)
    tn = Tb.sum(1).astype(np.float64)
    qn = Qb.sum(1).astype(np.float64)
    out = np.empty(len(Qb))
    for s in range(0, len(Qb), chunk):
        e = min(s + chunk, len(Qb))
        inter = (Qb[s:e].astype(np.uint8) @ Tb.T.astype(np.uint8)).astype(np.float64)
        union = qn[s:e, None] + tn[None, :] - inter
        sim = np.divide(inter, union, out=np.zeros_like(union), where=union > 0)
        out[s:e] = sim.max(1)
    return out


def main():
    import sys
    sys.path.insert(0, str(ROOT / "external/rxn_yields"))
    from rxn_yields.data import generate_buchwald_hartwig_rxns
    from drfp import DrfpEncoder

    df = pd.read_excel(XLSX, sheet_name="FullCV_01")
    df["rxn"] = generate_buchwald_hartwig_rxns(df)
    train = list(df.iloc[:2767]["rxn"])
    in_dom = [l.strip() for l in (R / "control_in_domain.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    suzuki = [l.strip() for l in (R / "suzuki_sample.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    ood_meta = json.load(open(R / "ood_forced_v2.json", encoding="utf-8"))["variants"]

    print(f"인코딩: 학습 {len(train)} / 범위안 {len(in_dom)} / Suzuki {len(suzuki)}", flush=True)
    enc = lambda xs: np.asarray(DrfpEncoder.encode(np.array(xs), **ENC), dtype=np.uint8)
    T = enc(train)
    out = {
        "train_n": len(train),
        "in_domain": {"rxn": in_dom, "max_tanimoto": [float(x) for x in max_tanimoto(enc(in_dom), T)]},
        "suzuki": {"rxn": suzuki, "max_tanimoto": [float(x) for x in max_tanimoto(enc(suzuki), T)]},
        "forced_ood": {m["id"]: float(x) for m, x in
                       zip(ood_meta, max_tanimoto(enc([m["rxn"] for m in ood_meta]), T))},
    }
    (R / "detector_distances.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    a = np.array(out["in_domain"]["max_tanimoto"]); b = np.array(out["suzuki"]["max_tanimoto"])
    print(f"  범위 안 (n={len(a)}) : 중앙값 {np.median(a):.3f}  최소 {a.min():.3f}")
    print(f"  Suzuki  (n={len(b)}) : 중앙값 {np.median(b):.3f}  최대 {b.max():.3f}")
    print(f"  두 분포 겹침: Suzuki 중 범위안 최솟값보다 높은 것 = {(b >= a.min()).sum()}건")


if __name__ == "__main__":
    main()
