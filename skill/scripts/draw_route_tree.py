# -*- coding: utf-8 -*-
"""보티옥세틴 역합성 경로 트리 (AiZynthFinder rank 6).

목표 물질에서 아래로 쪼개 내려가는 분기 트리.
잎 노드 3개는 모두 ZINC 재고(상용 원료)에서 끝난다.
"""
from pathlib import Path
import sys
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mol_common import (full_axes, place_mol, caption,
                        TARGET, INTER, STOCK, ACCENT, GREY)

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "report" / "figures" / "fig_route_tree.png"

FIG_W, FIG_H = 6.0, 5.95
fig = plt.figure(figsize=(FIG_W, FIG_H), facecolor="white")
ax = full_axes(fig)

Y0, Y1, Y2 = 0.820, 0.490, 0.185
X_TGT, X_PIP, X_INT, X_SH, X_ARI = 0.500, 0.155, 0.665, 0.475, 0.865

hw_t, hh_t = place_mol(ax, "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1", X_TGT, Y0,
                       width_pt=152, color=TARGET, lw=3.0)
hw_p, hh_p = place_mol(ax, "C1CNCCN1", X_PIP, Y1, width_pt=70, color=STOCK)
hw_i, hh_i = place_mol(ax, "Cc1ccc(Sc2ccccc2Br)c(C)c1", X_INT, Y1,
                       width_pt=134, color=INTER, lw=2.6)
hw_s, hh_s = place_mol(ax, "Sc1ccccc1Br", X_SH, Y2, width_pt=76, color=STOCK)
hw_a, hh_a = place_mol(ax, "Cc1ccc(I)c(C)c1", X_ARI, Y2, width_pt=76, color=STOCK)

# ---- 내부 노드는 이름표를 상자 옆에 둔다 (아래는 화살표가 지나간다) ----
ax.text(X_TGT - hw_t - 0.014, Y0, "목표 물질\n보티옥세틴", transform=ax.transAxes,
        ha="right", va="center", fontsize=8.0, fontweight="bold", color=TARGET,
        linespacing=1.6)
ax.text(X_TGT + hw_t + 0.014, Y0, "C18H22N2S\nMW 298.4\nPubChem CID 9966051",
        transform=ax.transAxes, ha="left", va="center", fontsize=7.2,
        color="#6b6b6b", linespacing=1.7)
ax.text(X_INT + hw_i + 0.014, Y1, "2단계 중간체\n브로모\n싸이오에터",
        transform=ax.transAxes, ha="left", va="center", fontsize=7.2,
        fontweight="bold", color=INTER, linespacing=1.6)

# ---- 잎 노드는 이름표를 상자 아래에 ----
caption(ax, X_PIP, Y1 - hh_p, "피페라진", "상용 원료", color=STOCK, fs=7.0, subfs=6.2, gap=0.008)
caption(ax, X_SH, Y2 - hh_s, "2-브로모티오페놀", "상용 원료", color=STOCK, fs=7.0, subfs=6.2, gap=0.008)
caption(ax, X_ARI, Y2 - hh_a, "1-요오도-2,4-다이메틸벤젠", "상용 원료", color=STOCK, fs=7.0, subfs=6.2, gap=0.008)


def retro(p0, p1):
    ax.add_patch(FancyArrowPatch(p0, p1, transform=ax.transAxes, arrowstyle="-|>",
                                 mutation_scale=24, lw=2.6, color=GREY,
                                 shrinkA=2, shrinkB=2))


retro((X_TGT - 0.060, Y0 - hh_t), (X_PIP, Y1 + hh_p + 0.006))
retro((X_TGT + 0.060, Y0 - hh_t), (X_INT, Y1 + hh_i + 0.006))
retro((X_INT - 0.060, Y1 - hh_i), (X_SH, Y2 + hh_s + 0.006))
retro((X_INT + 0.060, Y1 - hh_i), (X_ARI, Y2 + hh_a + 0.006))

BOX = dict(boxstyle="round,pad=0.55", facecolor="#fdf6ee", edgecolor="#d8c3a5", linewidth=1.4)
ax.text(0.376, Y1,
        "역합성 1단계\nC–N 결합 절단\n(Buchwald–Hartwig)\n\npolicy 0.093\n템플릿 문헌 3,171건",
        transform=ax.transAxes, ha="center", va="center", fontsize=7.2,
        color="#c62828", fontweight="bold", linespacing=1.8, bbox=BOX)
ax.text(0.670, Y2,
        "역합성 2단계\nC–S 결합 절단\n(아릴 싸이오에터화)\n\npolicy 0.933\n템플릿 문헌 290건",
        transform=ax.transAxes, ha="center", va="center", fontsize=7.2,
        color=ACCENT, fontweight="bold", linespacing=1.8, bbox=BOX)

fig.text(0.5, 0.968, "보티옥세틴 역합성 경로 트리  ·  AiZynthFinder 25개 경로 중 rank 6",
         ha="center", fontsize=11.0, fontweight="bold")
fig.text(0.5, 0.945,
         "공정 특허 WO 2013/102573 의 출발물질 조합과 일치하는 경로"
         " (rank 1은 원료를 사오는 1단계 경로라 제외)",
         ha="center", va="top", fontsize=7.2, color="#666666", linespacing=1.6)

ax.text(0.015, 0.330,
        "이름표 글자 색으로 구분한다.\n"
        "· 파랑 = 목표 물질\n"
        "· 보라 = 중간체\n"
        "· 초록 = 상용 원료 (ZINC 재고)에서 종료\n\n"
        "화살표는 역합성 방향, 즉 쪼개는 방향이다.\n"
        "실제 합성은 아래에서 위로 진행한다:\n"
        "2-브로모티오페놀 + 아릴 요오다이드\n"
        "→ 중간체 → 보티옥세틴",
        transform=ax.transAxes, ha="left", va="top", fontsize=7.2,
        color="#444444", linespacing=1.9,
        bbox=dict(boxstyle="round,pad=0.7", facecolor="#f5f5f5",
                  edgecolor="#cccccc", linewidth=1.2))

fig.savefig(OUT, dpi=300, facecolor="white")
print("저장:", OUT)
