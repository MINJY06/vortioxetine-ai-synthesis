"""탐지 필터의 실측 성능과 한계를 그림으로."""
import json, csv
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

R = Path(__file__).resolve().parents[2] / "results/yield_20261215T172122Z"


def main():
    d = json.load(open(R / "detector_distances.json", encoding="utf-8"))
    v = json.load(open(R / "detector_validation.json", encoding="utf-8"))
    sim_in = np.array(d["in_domain"]["max_tanimoto"])
    sim_sz = np.array(d["suzuki"]["max_tanimoto"])
    thr = v["thresholds"]["최솟값"]["threshold"]
    forced = d["forced_ood"]

    fig, ax = plt.subplots(1, 3, figsize=(17, 5))

    # (a) 전체 분포
    ax[0].hist(sim_sz, bins=30, color="#d62728", alpha=.75, label=f"Suzuki = 확실한 범위 밖 (n={len(sim_sz)})")
    ax[0].hist(sim_in, bins=30, color="#2ca02c", alpha=.75, label=f"적용범위 안 (n={len(sim_in)})")
    ax[0].axvline(thr, color="black", ls="--", lw=1.6, label=f"임계값 {thr:.3f}")
    ax[0].set_xlabel("학습 반응과의 최대 Tanimoto 유사도")
    ax[0].set_ylabel("반응 수")
    ax[0].set_title("(a) 반응 종류가 다르면 완벽히 갈린다\n겹침 0건, 사이가 텅 빔")
    ax[0].legend(fontsize=8)

    # (b) 경계 확대
    ax[1].hist(sim_in, bins=np.linspace(.83, .98, 40), color="#2ca02c", alpha=.75, label="적용범위 안")
    ax[1].axvline(thr, color="black", ls="--", lw=1.8, label=f"임계값 {thr:.3f}")
    for (k, s), c in zip(forced.items(), ["#ff7f0e", "#9467bd", "#1f77b4"]):
        if s >= .83:
            ax[1].axvline(s, color=c, lw=2.4, label=f"{k} {s:.3f}")
        else:   # 화면 왼쪽 밖이라 화살표로 표시
            ax[1].annotate(f"{k} {s:.3f}\n(왼쪽 바깥)", xy=(.832, 95), xytext=(.858, 95),
                           color=c, fontsize=8, va="center",
                           arrowprops=dict(arrowstyle="->", color=c, lw=1.8))
    ax[1].set_xlim(.83, .98)
    ax[1].set_xlabel("최대 Tanimoto 유사도 (경계 부분 확대)")
    ax[1].set_ylabel("반응 수")
    ax[1].set_title("(b) 경계 사례는 아슬아슬하다\nood_aryl_only는 0.001 차이로 겨우 차단")
    ax[1].legend(fontsize=8)

    # (c) 핵심 지표
    base = v["thresholds"]["최솟값"]["bad_without_filter_percent"]
    kept = v["thresholds"]["최솟값"]["bad_among_passed_percent"]
    bars = ax[2].bar(["필터 없이\n그냥 사용", "필터 통과분만\n사용"], [base, kept],
                     color=["#d62728", "#2ca02c"], width=.55)
    for b, val in zip(bars, [base, kept]):
        ax[2].text(b.get_x() + b.get_width() / 2, val + .7, f"{val:.1f}%", ha="center", fontsize=13, weight="bold")
    ax[2].set_ylabel("크게 틀린 예측의 비율 (오차 > 20%p)")
    ax[2].set_ylim(0, base * 1.3)
    ax[2].set_title("(c) '과하게 맞다고 할 확률'\n21.8% → 0.8% (약 27배 감소)")

    fig.tight_layout()
    fig.savefig(R / "fig_detector_validation.png", dpi=180)
    print("그림 저장:", R / "fig_detector_validation.png")


if __name__ == "__main__":
    main()
