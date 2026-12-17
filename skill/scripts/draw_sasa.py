# -*- coding: utf-8 -*-
"""피페라진 두 질소의 접근 가능 표면적(SASA) 비교. 보고서 8.4 절.

숫자는 전부 results/steric_20261216/steric_3d.json 에서 읽는다.
이 그림이 말하는 것: 두 번째 아릴화가 일어날 자유 질소는 반응 전과 사실상 똑같이
열려 있다. 0 으로 막힌 쪽은 이미 아릴기가 붙어 N-H 가 없어진 자리라 선택성의
원인이 아니라 결과다. 그래서 분자가 스스로 두 번째 반응을 막는다고 읽으면 안 된다.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import rcParams

rcParams["font.family"] = "Malgun Gothic"
rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[2]
D = json.loads((ROOT / "results" / "steric_20261216" / "steric_3d.json")
               .read_text(encoding="utf-8"))
_before = D["piperazine_before_reaction"]
_after = D["sites"]
B1 = _before[0]["sasa_probe_2.0_A2"]
B2 = _before[1]["sasa_probe_2.0_A2"]
A_ARYL = _after["N_aryl"]["sasa_probe_2.0_A2"]
A_FREE = _after["N_free"]["sasa_probe_2.0_A2"]
Q1 = _before[0]["pm7_charge"]
Q2 = _before[1]["pm7_charge"]
Q_ARYL = _after["N_aryl"]["pm7_charge"]
Q_FREE = _after["N_free"]["pm7_charge"]
OUT = ROOT / "report" / "figures" / "fig_sasa.png"

TEAL = "#0F7F7F"
RED = "#C0392B"
GREY = "#9AA3A8"
INK = "#1F2937"
MUT = "#60666B"

fig, ax = plt.subplots(figsize=(7.4, 3.55), dpi=240)
fig.subplots_adjust(left=0.085, right=0.985, top=0.80, bottom=0.21)

labels = ["질소 ①", "질소 ②", "아릴기가 붙은 질소", "남은 자유 질소"]
vals = [B1, B2, A_ARYL, A_FREE]
colors = [TEAL, TEAL, GREY, TEAL]
x = [0, 1, 2.55, 3.55]

bars = ax.bar(x, vals, width=0.68, color=colors, zorder=3)
for xi, v in zip(x, vals):
    ax.text(xi, v + 0.7, "%.2f Å²" % v, ha="center", va="bottom",
            fontsize=11, fontweight="bold", color=INK, zorder=4)

ax.set_xticks(x)
ax.set_xticklabels(labels, fontsize=10, color=INK)
ax.set_ylabel("접근 가능 표면적 SASA (Å²)", fontsize=9.5, color=MUT)
ax.set_ylim(0, 27.5)
ax.tick_params(axis="y", labelsize=8.5, colors=MUT)
ax.grid(axis="y", color="#E3E8E8", lw=0.8, zorder=0)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color("#C8D2D2")

# 구간 제목
ax.set_yticks([0, 5, 10, 15, 20])
ax.text(0.5, 26.1, "반응 전 — 두 질소", ha="center", va="center",
        fontsize=10, fontweight="bold", color=MUT)
ax.text(3.05, 26.1, "1회 커플링 후", ha="center", va="center",
        fontsize=10, fontweight="bold", color=MUT)
ax.axvline(1.78, color="#D8DEDE", lw=1.0, zorder=1)

# 핵심: 17.03 -> 17.17 사실상 그대로
ax.annotate("", xy=(3.55, 20.3), xytext=(1.0, 20.3),
            arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=1.6,
                            connectionstyle="arc3,rad=-0.10"))
ax.text(2.28, 22.3, "반응 전과 사실상 같다 — 17.03 → 17.17", ha="center",
        va="bottom", fontsize=10, fontweight="bold", color=TEAL)

# 0.00 설명
ax.plot([2.21, 2.89], [0.08, 0.08], color=GREY, lw=3.0, solid_capstyle="butt", zorder=4)
ax.annotate("N–H 가 없어 애초에\n다시 반응할 수 없는 자리\n— 선택성의 원인이 아니라 결과",
            xy=(2.55, 3.1), xytext=(2.55, 11.4), ha="center", va="center",
            fontsize=9.0, color=MUT, linespacing=1.65,
            arrowprops=dict(arrowstyle="-|>", color=GREY, lw=1.2))

ax.set_title("두 번째 아릴화를 막는 것은 분자 자체가 아니다",
             fontsize=12.5, fontweight="bold", color=INK, pad=24, loc="left", x=-0.02)
ax.text(-0.02, 1.075, "RDKit 3차원 좌표 + rdFreeSASA (탐침 2.0 Å) · 전하는 MOPAC PM7",
        transform=ax.transAxes, fontsize=8.6, color=MUT, va="bottom")

fig.text(0.085, 0.045,
         "PM7 전하   반응 전 두 질소 %.3f / %.3f      →      "
         "반응 후 아릴 쪽 %.3f, 자유 쪽 %.3f  (차이 %.3f)"
         % (Q1, Q2, Q_ARYL, Q_FREE, abs(Q_FREE - Q_ARYL)),
         fontsize=8.8, color=MUT)

OUT.parent.mkdir(exist_ok=True)
fig.savefig(OUT, dpi=240, facecolor="white")
print("saved:", OUT)
