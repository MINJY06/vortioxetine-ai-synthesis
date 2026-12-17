# -*- coding: utf-8 -*-
"""보티옥세틴 정방향 합성 흐름 + 단계별 조건 (ASKCOS v2 / Parrot).

출발물질 -> 중간체 -> 보티옥세틴. 화살표 아래에 예측된 반응 조건을 적는다.
"""
from pathlib import Path
import sys
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mol_common import (full_axes, place_mol, caption,
                        TARGET, INTER, STOCK, WARN, ACCENT, GREY)

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "report" / "figures" / "fig_route_forward.png"

FIG_W, FIG_H = 15.0, 12.6
fig = plt.figure(figsize=(FIG_W, FIG_H), facecolor="white")
ax = full_axes(fig)

SH = "Sc1ccccc1Br"
ARI = "Cc1ccc(I)c(C)c1"
INTM = "Cc1ccc(Sc2ccccc2Br)c(C)c1"
PIP = "C1CNCCN1"
VOR = "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1"

YA, YB = 0.705, 0.265
AX0, AX1 = 0.405, 0.610


def plus(x, y):
    ax.text(x, y, "+", transform=ax.transAxes, ha="center", va="center",
            fontsize=26, color=GREY)


def arrow(y):
    ax.add_patch(FancyArrowPatch((AX0, y), (AX1, y), transform=ax.transAxes,
                                 arrowstyle="-|>", mutation_scale=26, lw=3.0,
                                 color="#333333"))


# ================= 1단계 =================
hw, hh = place_mol(ax, SH, 0.090, YA, width_pt=150, color=STOCK)
caption(ax, 0.090, YA - hh, "2-브로모티오페놀", "Sc1ccccc1Br", color=STOCK, fs=11.5, subfs=9.2)
plus(0.192, YA)
hw, hh = place_mol(ax, ARI, 0.295, YA, width_pt=150, color=STOCK)
caption(ax, 0.295, YA - hh, "1-요오도-2,4-다이메틸벤젠", "Cc1ccc(I)c(C)c1",
        color=STOCK, fs=11.5, subfs=9.2)
arrow(YA)
hw_i, hh_i = place_mol(ax, INTM, 0.800, YA, width_pt=270, color=INTER, lw=2.6)
caption(ax, 0.800, YA - hh_i, "브로모 싸이오에터 중간체", "Cc1ccc(Sc2ccccc2Br)c(C)c1",
        color=INTER, fs=12, subfs=9.2)

ax.text((AX0 + AX1) / 2, YA + 0.022, "1단계  ·  C–S 결합 형성", transform=ax.transAxes,
        ha="center", va="bottom", fontsize=13, fontweight="bold", color=ACCENT)
ax.text((AX0 + AX1) / 2, YA + 0.004, "Ullmann 타입 싸이오에터화", transform=ax.transAxes,
        ha="center", va="bottom", fontsize=10.5, color="#777777")
ax.text((AX0 + AX1) / 2, YA - 0.028,
        "Cu 촉매  /  KOH  /  170 °C\n\n"
        "ASKCOS v2 1위 (score 0.084)\nParrot 1위도 Cu + KOH로 일치",
        transform=ax.transAxes, ha="center", va="top", fontsize=11.5,
        color="#333333", linespacing=1.75,
        bbox=dict(boxstyle="round,pad=0.6", facecolor="#eef6ee",
                  edgecolor="#9ccc9c", linewidth=1.4))

# ================= 2단계 =================
hw, hh = place_mol(ax, INTM, 0.108, YB, width_pt=195, color=INTER, lw=2.6)
caption(ax, 0.108, YB - hh, "중간체 (1단계 생성물)", color=INTER, fs=11.5)
plus(0.230, YB)
hw, hh = place_mol(ax, PIP, 0.305, YB, width_pt=112, color=STOCK)
caption(ax, 0.305, YB - hh, "피페라진", "C1CNCCN1", color=STOCK, fs=11.5, subfs=9.2)
arrow(YB)
hw_v, hh_v = place_mol(ax, VOR, 0.800, YB, width_pt=300, color=TARGET, lw=3.0)
caption(ax, 0.800, YB - hh_v, "보티옥세틴 (최종 생성물)", "C18H22N2S  ·  MW 298.4",
        color=TARGET, fs=13, subfs=10)

ax.text((AX0 + AX1) / 2, YB + 0.022, "2단계  ·  C–N 결합 형성", transform=ax.transAxes,
        ha="center", va="bottom", fontsize=13, fontweight="bold", color=WARN)
ax.text((AX0 + AX1) / 2, YB + 0.004, "Buchwald–Hartwig 아민화", transform=ax.transAxes,
        ha="center", va="bottom", fontsize=10.5, color="#777777")
ax.text((AX0 + AX1) / 2, YB - 0.028,
        "Pd(dba)2  /  BINAP  /  NaOtBu\n톨루엔  /  101.5 °C\n\n"
        "ASKCOS v2 1위 (score 0.122)\n"
        "Parrot 1위는 '물, 촉매 없음' - 화학적으로 불가능.\n"
        "올바른 조건은 3위에서야 나오고 Pd도 빠져 있다.",
        transform=ax.transAxes, ha="center", va="top", fontsize=11.5,
        color="#333333", linespacing=1.75,
        bbox=dict(boxstyle="round,pad=0.6", facecolor="#fdeeee",
                  edgecolor="#e2a0a0", linewidth=1.4))

# ================= 1단계 -> 2단계 연결 =================
ax.add_patch(FancyArrowPatch((0.915, 0.612), (0.112, 0.472), transform=ax.transAxes,
                             arrowstyle="-|>", mutation_scale=26, lw=2.6,
                             color=INTER, linestyle="--",
                             connectionstyle="arc3,rad=-0.18"))
ax.text(0.470, 0.408, "1단계 생성물을 분리해 그대로 2단계 원료로 투입한다",
        transform=ax.transAxes, ha="center", va="center", fontsize=12,
        color=INTER, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.5", facecolor="white",
                  edgecolor=INTER, linewidth=1.3))

# ================= 수율 판정 =================
ax.text(0.5, 0.055,
        "수율 예측 결과:  1단계는 수율 모델(Buchwald–Hartwig 전용)의 대상 반응이 아니다.  "
        "2단계는 대상 반응이지만 적용범위 밖으로 판정되어 차단했다 (3/3 BLOCK).\n"
        "차단 근거 - [명부] 피페라진과 브로모 싸이오에터가 학습 명단에 없음,  "
        "[구조] 모델이 받는 1차 방향족 아민(NH2-c) 형태가 아님.  계산값은 나오지만 보고하지 않는다.",
        transform=ax.transAxes, ha="center", va="center", fontsize=11.8,
        color="#8a1f1f", linespacing=1.9,
        bbox=dict(boxstyle="round,pad=0.8", facecolor="#fff6f6",
                  edgecolor=WARN, linewidth=2.0))

fig.text(0.5, 0.970, "보티옥세틴 2단계 합성 경로와 예측 조건",
         ha="center", fontsize=20, fontweight="bold")
fig.text(0.5, 0.945,
         "경로: AiZynthFinder rank 6   |   조건: ASKCOS v2 context_recommender, Parrot   |   "
         "수율: YieldBERT + DRFP (적용범위 차단기 적용)",
         ha="center", fontsize=11.5, color="#666666")

fig.savefig(OUT, dpi=170, facecolor="white")
print("저장:", OUT)
