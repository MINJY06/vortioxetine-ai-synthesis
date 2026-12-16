# -*- coding: utf-8 -*-
"""수율 모델 성능을 그림 한 장으로. 보고서 메모 12 ("숫자가 너무 많아 이해가 안 된다").

근거 파일의 comparison_warning 을 지킨다: 시험 집합이 다른 모델은 같은 축에
나란히 세우지 않는다. 그래서 묶음을 둘로 나누고 각 묶음에 시험 집합을 적는다.

  왼쪽  적용범위 안과 밖      - YieldBERT BH 체크포인트, 서로 다른 시험 집합이지만
                               '같은 모델'을 범위 안/밖에서 쓴 결과라 대비가 목적이다
  오른쪽 같은 시험 집합 비교   - 피페라진 1,211건에서 전용 모델 vs 평균값 찍기

세로축은 MAE(%p)다. R² 는 막대 위에 같이 적는다. 숫자를 외우게 하려는 그림이
아니라 '어디서 쓸 수 있고 어디서 못 쓰는가'를 한눈에 보이려는 그림이다.
"""
import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parents[2]

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

GOOD = "#00968f"    # 쓸 수 있는 구간
BAD = "#c62828"     # 못 쓰는 구간
PLAIN = "#9aa5ad"   # 기준선(평균값 찍기)
INK = "#1a1a1a"
GREY = "#5a5a5a"


def panel(ax, title, subtitle, bars, ymax):
    """bars: [(이름, MAE, R2, 색)]"""
    xs = range(len(bars))
    ax.bar(xs, [b[1] for b in bars], width=0.46,
           color=[b[3] for b in bars], edgecolor="none", zorder=3)
    for x, (name, mae, r2, _c) in zip(xs, bars):
        ax.text(x, mae + ymax * 0.030, "%.2f %%p" % mae, ha="center", va="bottom",
                fontsize=7.4, fontweight="bold", color=INK)
        ax.text(x, mae + ymax * 0.105, "R$^2$ %.3f" % r2, ha="center", va="bottom",
                fontsize=6.4, color=GREY)
    ax.set_xticks(list(xs))
    ax.set_xticklabels([b[0] for b in bars], fontsize=6.6)
    ax.set_ylim(0, ymax)
    ax.set_ylabel("평균 절대 오차 MAE (%p)", fontsize=6.8)
    ax.tick_params(labelsize=6.4)
    ax.set_title(title, fontsize=8.2, fontweight="bold", color=INK, pad=14)
    ax.text(0.5, 1.012, subtitle, transform=ax.transAxes, ha="center", va="bottom",
            fontsize=6.5, color=GREY)
    ax.grid(axis="y", color="#e3e8ec", lw=1.0, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#c9d2d8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", required=True, type=Path)
    ap.add_argument("--output", type=Path,
                    default=ROOT / "figures" / "fig_yield_models.png")
    args = ap.parse_args()

    y = json.loads(args.evidence.read_text(encoding="utf-8"))["yield"]
    a1 = y["axis_1_applicability"]
    a2 = y["axis_2_accuracy"]
    a3 = y["axis_3_specialist_model"]

    ind = a1["in_domain_performance"]
    ood = a1["out_of_domain_demo"]
    spec = a3["specialist"]
    base = a3["baseline_mean"]

    fig, axes = plt.subplots(1, 2, figsize=(6.0, 4.35), dpi=300)
    fig.patch.set_facecolor("white")

    panel(axes[0],
          "같은 모델을 적용범위 안과 밖에서 쓰면",
          "YieldBERT Buchwald–Hartwig 체크포인트",
          [("범위 안\n(시험 %s건)" % format(ind["n_test"], ","), ind["mae_percentage_points"],
            ind["r2"], GOOD),
           ("범위 밖\n(%s)" % ood["dataset"], ood["mae_percentage_points"],
            ood["r2"], BAD)],
          ymax=30.0)

    panel(axes[1],
          "적용범위를 좁히면 정확해지는가",
          "피페라진 반응만 모은 같은 시험 집합 %s건" % format(a3["n_test"], ","),
          [("전용 모델\n(DRFP + XGBoost)", spec["mae_percentage_points"],
            spec["r2"], BAD),
           ("평균값 찍기\n(기준선)", base["mae_percentage_points"],
            base["r2"], PLAIN)],
          ymax=30.0)

    fig.suptitle("수율 모델은 어디까지 쓸 수 있는가", fontsize=11,
                 fontweight="bold", color=INK, y=0.980)

    gain = a3["gain_over_guessing_mean_pp"]
    fig.text(0.5, 0.098,
             "왼쪽  적용범위 안에서는 평균 %.2f %%p 로 정확하지만, 범위를 벗어나면\n"
             "R$^2$ 가 음수가 되어 평균값을 찍는 것보다 못하다.\n"
             "오른쪽  피페라진 반응 %s건을 모아 전용 모델을 학습시켜도\n"
             "평균값 찍기보다 MAE 가 %.2f %%p 나은 데 그친다. 범위를 좁혀도 풀리지 않는다.\n"
             "일반 USPTO 모델(MAE %.2f %%p, 시험 %s건)은 시험 집합이 달라 같은 축에 세우지 않았다."
             % (ind["mae_percentage_points"], format(a3["n_reactions"], ","),
                gain, a2["test_performance"]["mae_percentage_points"],
                format(a2["test_performance"]["n"], ",")),
             ha="center", va="center", fontsize=6.4, color=INK, linespacing=1.7)

    fig.subplots_adjust(left=0.105, right=0.980, top=0.850, bottom=0.350, wspace=0.30)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=300, facecolor="white")
    plt.close(fig)
    print("저장:", args.output.relative_to(ROOT))


if __name__ == "__main__":
    main()
