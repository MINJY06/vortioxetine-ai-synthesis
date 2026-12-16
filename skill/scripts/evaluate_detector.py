"""
탐지 필터의 실제 오경보율/놓침율, 그리고 '통과시켰는데 틀릴 확률'을 측정한다.

설계
----
- 임계값 설정용(calibration)과 평가용(evaluation)을 분리한다. 같은 데이터로
  기준을 정하고 채점하면 성능이 과대평가되기 때문이다.
- 확실한 범위 밖 사례로 Suzuki-Miyaura 500건을 쓴다. 같은 Pd 커플링 계열이지만
  C-C 결합을 만드는 다른 반응이고, 참값이 있어 실제 오차를 계산할 수 있다.
- 최종 관심 지표: 필터가 '써도 된다'고 통과시킨 것 중 실제로 크게 틀린 비율.
"""
import json, csv, statistics as st
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parents[2] / "results/yield_20261215T172122Z"
BIG_ERROR = 20.0  # %p. 이보다 크게 빗나가면 '쓸 수 없는 예측'으로 본다


def main():
    d = json.load(open(R / "detector_distances.json", encoding="utf-8"))
    sim_in = np.array(d["in_domain"]["max_tanimoto"])
    sim_sz = np.array(d["suzuki"]["max_tanimoto"])

    true_in = np.array([float(r["true_yield_percent"]) for r in
                        csv.DictReader(open(R / "control_in_domain.csv", encoding="utf-8"))])
    pred_in = np.array([p["yield_percent"] for p in
                        json.load(open(R / "control_fullcv01.json", encoding="utf-8"))["predictions"]])
    true_sz = np.array([float(r["true_yield_percent"]) for r in
                        csv.DictReader(open(R / "suzuki_sample.csv", encoding="utf-8"))])
    pred_sz = np.array([p["yield_percent"] for p in
                        json.load(open(R / "suzuki_bh_pred.json", encoding="utf-8"))["predictions"]])
    err_in, err_sz = np.abs(pred_in - true_in), np.abs(pred_sz - true_sz)

    # 홀수/짝수로 분리: 임계값은 cal 에서만 정한다
    cal, ev = np.arange(len(sim_in)) % 2 == 0, np.arange(len(sim_in)) % 2 == 1

    results = {}
    for pname, q in [("최솟값", 0.0), ("1퍼센타일", 1.0), ("5퍼센타일", 5.0)]:
        thr = np.percentile(sim_in[cal], q) if q else sim_in[cal].min()
        pass_in, pass_sz = sim_in[ev] >= thr, sim_sz >= thr
        n_pass = pass_in.sum() + pass_sz.sum()
        bad_pass = (err_in[ev][pass_in] > BIG_ERROR).sum() + (err_sz[pass_sz] > BIG_ERROR).sum()
        base_bad = ((err_in[ev] > BIG_ERROR).sum() + (err_sz > BIG_ERROR).sum()) / (ev.sum() + len(sim_sz))
        results[pname] = {
            "threshold": float(thr),
            "false_alarm_rate_percent": float(100 * (~pass_in).mean()),
            "miss_rate_suzuki_percent": float(100 * pass_sz.mean()),
            "n_passed": int(n_pass),
            "bad_among_passed_percent": float(100 * bad_pass / n_pass) if n_pass else None,
            "bad_without_filter_percent": float(100 * base_bad),
            "mae_among_passed": float(np.concatenate([err_in[ev][pass_in], err_sz[pass_sz]]).mean()) if n_pass else None,
        }

    out = {
        "definition": {
            "big_error_threshold_percent_points": BIG_ERROR,
            "false_alarm": "적용범위 안인데 필터가 막아버린 비율(평가용 594건 기준)",
            "miss": "확실한 범위 밖(Suzuki 500건)인데 필터가 통과시킨 비율",
            "bad_among_passed": "필터가 통과시킨 것 중 실제 오차가 20%p를 넘는 비율 = '과하게 맞다고 할 확률'",
        },
        "model_performance": {
            "in_domain_eval": {"n": int(ev.sum()), "mae": float(err_in[ev].mean()),
                               "big_error_rate_percent": float(100 * (err_in[ev] > BIG_ERROR).mean())},
            "suzuki_hard_ood": {"n": len(err_sz), "mae": float(err_sz.mean()),
                                "big_error_rate_percent": float(100 * (err_sz > BIG_ERROR).mean())},
        },
        "distance_separation": {
            "in_domain_min": float(sim_in.min()), "in_domain_median": float(np.median(sim_in)),
            "suzuki_max": float(sim_sz.max()), "suzuki_median": float(np.median(sim_sz)),
            "overlap_count": int((sim_sz >= sim_in.min()).sum()),
        },
        "thresholds": results,
        "forced_ood": d["forced_ood"],
    }
    (R / "detector_validation.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== 모델 자체 성능 ===")
    m = out["model_performance"]
    print(f"  적용범위 안 (n={m['in_domain_eval']['n']}): MAE {m['in_domain_eval']['mae']:.2f} %p, "
          f"20%p 초과 오차 {m['in_domain_eval']['big_error_rate_percent']:.1f}%")
    print(f"  Suzuki     (n={m['suzuki_hard_ood']['n']}): MAE {m['suzuki_hard_ood']['mae']:.2f} %p, "
          f"20%p 초과 오차 {m['suzuki_hard_ood']['big_error_rate_percent']:.1f}%")
    print()
    s = out["distance_separation"]
    print(f"=== 지문 거리 분리도 ===")
    print(f"  범위 안 최솟값 {s['in_domain_min']:.3f} / Suzuki 최댓값 {s['suzuki_max']:.3f} / 겹침 {s['overlap_count']}건")
    print()
    print("=== 임계값별 성능 (임계값은 별도 절반에서 설정) ===")
    print(f"{'기준':12s} {'임계값':>8s} {'오경보':>8s} {'놓침':>8s} {'통과한 것 중 오답':>16s} {'필터 없을 때':>12s}")
    for k, v in results.items():
        print(f"{k:12s} {v['threshold']:8.3f} {v['false_alarm_rate_percent']:7.1f}% "
              f"{v['miss_rate_suzuki_percent']:7.1f}% {v['bad_among_passed_percent']:15.1f}% "
              f"{v['bad_without_filter_percent']:11.1f}%")


if __name__ == "__main__":
    main()
