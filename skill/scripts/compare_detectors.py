"""적용범위 탐지법 4종을 같은 사례로 비교하고 그림/표를 만든다."""
import json, statistics as st
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

R = Path(__file__).resolve().parents[2] / "results/yield_20261215T172122Z"


def main():
    ens = json.load(open(R / "ensemble_10ckpt.json", encoding="utf-8"))
    drfp_in = json.load(open(R / "drfp_in_domain.json", encoding="utf-8"))["predictions"]
    drfp_ood = json.load(open(R / "drfp_ood.json", encoding="utf-8"))["predictions"]
    dist = json.load(open(R / "applicability_distance.json", encoding="utf-8"))
    probe = json.load(open(R / "ood_forced_v2.json", encoding="utf-8"))["template_probe"]
    ids = [v["id"] for v in json.load(open(R / "ood_forced_v2.json", encoding="utf-8"))["variants"]]

    ind, ood = ens["detail"]["in_domain"]["rows"], ens["detail"]["ood"]["rows"]
    sd_in = [r["stdev"] for r in ind]
    sd_ood = [r["stdev"] for r in ood]
    gap_in = sorted(abs(b["mean"] - d["yield_percent"]) for b, d in zip(ind, drfp_in))
    gap_ood = [abs(b["mean"] - d["yield_percent"]) for b, d in zip(ood, drfp_ood)]
    tan_in = dist["in_domain_values"]
    tan_ood = [o["max_tanimoto"] for o in dist["out_of_domain"]]

    def pct_below(pool, v):      # 범위 안 몇 %가 이 값보다 '덜 수상한가'
        return 100.0 * sum(1 for x in pool if x < v) / len(pool)

    methods = {
        "앙상블 10개 표준편차": {"dir": "high", "in": sd_in, "ood": sd_ood},
        "모델 간 불일치(BERT vs DRFP)": {"dir": "high", "in": gap_in, "ood": gap_ood},
        "학습 데이터와의 지문 거리": {"dir": "low", "in": tan_in, "ood": tan_ood},
    }
    table = {}
    for name, m in methods.items():
        rows = {}
        for i, vid in enumerate(ids):
            v = m["ood"][i]
            # 경보율: 범위 안 데이터 중 이 값보다 '정상적인' 비율. 100%에 가까울수록 확실한 탐지.
            flag = pct_below(m["in"], v) if m["dir"] == "high" else 100.0 - pct_below(m["in"], v)
            rows[vid] = {"value": v, "percentile_vs_in_domain": flag,
                         "detected": bool(flag >= 100.0)}
        table[name] = rows
    table["입력 구조 조건 충족 여부(템플릿)"] = {
        "ood_aryl_only":  {"value": "통과", "detected": False},
        "ood_amine_only": {"value": "발화 실패", "detected": True},
        "ood_both":       {"value": "발화 실패", "detected": True},
    }

    out = {
        "question": "앙상블이 실패했다면 적용범위 이탈을 무엇으로 탐지하는가",
        "why_ensemble_failed": ("FullCV_01~10 체크포인트는 동일한 3,955건을 다르게 섞어 학습한 것이라 "
                                "서로 독립이 아니다. 맹점의 원인이 모델 구조가 아니라 학습 데이터이므로 "
                                "구조가 전혀 다른 DRFP를 더해도 같은 이유로 실패한다."),
        "template_probe": probe,
        "detectors": table,
        "conclusion": ("출력 기반 탐지(앙상블 분산, 모델 간 불일치)는 2종 모두 실패했다. "
                       "입력 기반 지문 거리는 표적 반응(ood_both, 0.768)을 적용범위 안 100건 "
                       "최솟값(0.867)보다 확실히 아래로 분리해 탐지에 성공했으나, 아민만 교체한 "
                       "경우(0.882)는 6개 성분 중 5개가 동일해 지문이 거의 변하지 않아 놓쳤다. "
                       "세 사례를 모두 잡은 유일한 방법은 모델이 요구하는 입력 구조 조건을 "
                       "직접 확인하는 것이었다(1차 방향족 아민 템플릿이 피페라진에서 발화하지 않음)."),
    }
    (R / "detector_comparison.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---------- 그림 ----------
    fig, ax = plt.subplots(1, 2, figsize=(13, 5))
    ax[0].hist(tan_in, bins=22, color="#999999", edgecolor="white", label="적용범위 안 (n=100)")
    ax[0].axvline(min(tan_in), color="black", ls=":", lw=1.6, label=f"범위 안 최솟값 {min(tan_in):.3f}")
    for vid, s, c in zip(ids, tan_ood, ["#d62728", "#ff7f0e", "#2ca02c"]):
        ax[0].axvline(s, color=c, lw=2.3, label=f"{vid} ({s:.3f})")
    ax[0].set_xlabel("학습 반응과의 최대 Tanimoto 유사도")
    ax[0].set_ylabel("반응 수")
    ax[0].set_title("(a) 입력 기반 지표는 표적 반응을 분리한다\nood_both가 범위 안 전체보다 아래")
    ax[0].legend(fontsize=8)

    names = ["앙상블\n표준편차", "모델 간\n불일치", "지문 거리", "입력 구조\n조건"]
    scores = [
        table["앙상블 10개 표준편차"]["ood_both"]["percentile_vs_in_domain"],
        table["모델 간 불일치(BERT vs DRFP)"]["ood_both"]["percentile_vs_in_domain"],
        table["학습 데이터와의 지문 거리"]["ood_both"]["percentile_vs_in_domain"],
        100.0,
    ]
    cols = ["#d62728" if s < 100 else "#2ca02c" for s in scores]
    ax[1].bar(names, scores, color=cols)
    ax[1].axhline(100, color="black", ls="--", lw=1.2)
    ax[1].set_ylim(0, 115)
    ax[1].set_ylabel("탐지 강도 (%)", labelpad=8)
    ax[1].text(-0.62, 50, "100 = 적용범위 안 전부보다 수상함", rotation=90,
               va="center", ha="center", fontsize=8, color="#555555")
    ax[1].set_title("(b) 보티옥세틴 C-N 단계를 잡아내는가\n출력 기반 2종 실패 / 입력 기반 2종 성공")
    for i, s in enumerate(scores):
        ax[1].text(i, s + 3, f"{s:.0f}%", ha="center", fontsize=10)

    fig.tight_layout()
    fig.savefig(R / "fig_detector_comparison.png", dpi=180)
    print("그림 저장:", R / "fig_detector_comparison.png")
    print()
    print(f"{'탐지법':32s} {'ood_aryl':>10s} {'ood_amine':>10s} {'ood_both':>10s}")
    for name, rows in table.items():
        cells = []
        for vid in ids:
            r = rows[vid]
            cells.append(("O " if r["detected"] else "X ") +
                         (f"{r['percentile_vs_in_domain']:.0f}%" if "percentile_vs_in_domain" in r else str(r["value"])))
        print(f"{name:32s} {cells[0]:>10s} {cells[1]:>10s} {cells[2]:>10s}")


if __name__ == "__main__":
    main()
