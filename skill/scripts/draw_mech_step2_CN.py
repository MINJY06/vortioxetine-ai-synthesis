# -*- coding: utf-8 -*-
"""2단계 C-N 커플링(Buchwald-Hartwig) 메커니즘.
촉매 사이클 + 전자 이동 화살표 + nucleophile/electrophile + 형식전하."""
import sys
from pathlib import Path
import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mech_common import (blank, species, label, cyc_arrow, epush, charge, legend,
                         NU, EL, ARROW, METAL, GREY)

sys.stdout.reconfigure(encoding="utf-8")
OUT = Path(__file__).resolve().parents[2] / "report" / "figures" / "fig_mech_step2_CN.png"

fig = plt.figure(figsize=(12.5, 16.2))
gs = fig.add_gridspec(3, 1, height_ratios=[1.46, 0.80, 0.92], hspace=0.14)
fig.suptitle("2단계  C\u2013N 커플링 (Buchwald\u2013Hartwig 아민화) 메커니즘",
             fontsize=18, fontweight="bold", y=0.975)
fig.text(0.5, 0.952, "Ar\u2013Br  +  피페라진  \u2192  보티옥세틴      촉매 Pd(dba)\u2082 / BINAP,  염기 NaOtBu,  톨루엔 102\u2103",
         ha="center", fontsize=12, color=GREY)

# ─────────────────────────── (1) 촉매 사이클 ───────────────────────────
ax = fig.add_subplot(gs[0]); blank(ax)
label(ax, 0.5, 0.975, "\u3010 촉매 사이클 \u3011  Pd는 0가 \u2194 2가를 오가며 재생된다", fs=14, weight="bold", color="#111")
cx, cy, r = 0.5, 0.47, 0.305

species(ax, cx, cy + r, "L\u2082Pd(0)\n활성 촉매", color=METAL, fs=13, weight="bold", bc="#f3e5f5", ec=METAL)
species(ax, cx + r + 0.055, cy, "Ar\u2013Pd(II)L\u2082\u2013Br\n산화적 첨가 생성물", color="#111", fs=12, bc="#ffffff")
species(ax, cx, cy - r, "[ Ar\u2013Pd(II)L\u2082\u2013N(H)R\u2082 ]$^+$  Br$^-$\n아민 배위 착물", color="#111", fs=12, bc="#ffffff")
species(ax, cx - r - 0.055, cy, "Ar\u2013Pd(II)L\u2082\u2013NR\u2082\n아미도 착물", color="#111", fs=12, bc="#ffffff")

for a, b in ((90, 0), (0, 270), (270, 180), (180, 90)):
    cyc_arrow(ax, cx, cy, r, a, b, shrink=58)

label(ax, cx + 0.300, cy + 0.300, "\u2460 산화적 첨가\noxidative addition", fs=11.5, weight="bold", color=METAL)
label(ax, cx + 0.455, cy + 0.165, "+ Ar\u2013Br", fs=11, color=EL)
label(ax, cx + 0.300, cy - 0.300, "\u2461 아민 배위\ncoordination", fs=11.5, weight="bold", color=METAL)
label(ax, cx + 0.420, cy - 0.185, "+ HNR\u2082", fs=11, color=NU)
label(ax, cx - 0.300, cy - 0.300, "\u2462 탈양성자화\ndeprotonation", fs=11.5, weight="bold", color=METAL)
label(ax, cx - 0.430, cy - 0.180, "+ $^-$OtBu\n\u2013 HOtBu,  \u2013 Br$^-$", fs=11, color=NU)
label(ax, cx - 0.300, cy + 0.300, "\u2463 환원적 제거\nreductive elimination", fs=11.5, weight="bold", color=METAL)
label(ax, cx - 0.410, cy + 0.168, "\u2013 Ar\u2013NR\u2082 (생성물)", fs=11, weight="bold", color="#2e7d32")

label(ax, cx, cy + 0.045, "Pd 산화수", fs=12, weight="bold", color=METAL)
label(ax, cx, cy - 0.015, "0 \u2192 +2 \u2192 0", fs=14, weight="bold", color=METAL)
label(ax, cx, cy - 0.072, "(산화 \u2192 환원 \u2192 재생)", fs=10.5, color=GREY)

# ─────────────────── (2) 상세 \u2460 산화적 첨가 ───────────────────
ax = fig.add_subplot(gs[1]); blank(ax)
label(ax, 0.5, 0.95, "\u3010 상세 \u2460 \u3011 산화적 첨가 \u2014 Pd가 C\u2013Br 결합 사이로 끼어든다", fs=13.5, weight="bold", color="#111")

label(ax, 0.105, 0.60, "L\u2082Pd", fs=19, weight="bold", color=METAL)
label(ax, 0.163, 0.655, "0", fs=12, weight="bold", color=METAL)
label(ax, 0.168, 0.585, "\u02d0\u02d0", fs=16, weight="bold", color=NU)      # 비공유 전자쌍
label(ax, 0.105, 0.44, "nucleophile\n(전자 풍부)", fs=10.5, weight="bold", color=NU)

label(ax, 0.345, 0.60, "Ar", fs=19, weight="bold", color="#111")
label(ax, 0.397, 0.60, "\u2014", fs=19, color="#111")
label(ax, 0.448, 0.60, "Br", fs=19, weight="bold", color="#111")
label(ax, 0.345, 0.44, "electrophile 역할\n(전하는 δ+ 가 아님)", fs=9.8, weight="bold", color=EL)
label(ax, 0.362, 0.700, "C –0.03", fs=10, weight="bold", color=GREY)
label(ax, 0.482, 0.697, "Br –0.04", fs=10, weight="bold", color=GREY)

epush(ax, (0.185, 0.625), (0.318, 0.645), rad=-0.40)          # Pd 전자쌍 → 탄소
label(ax, 0.247, 0.775, "전자쌍이 Pd \u2192 C", fs=10, weight="bold", color=ARROW)
epush(ax, (0.400, 0.555), (0.455, 0.505), rad=0.45)           # C\u2013Br 결합전자 → Br
label(ax, 0.545, 0.425, "C\u2013Br 결합전자 \u2192 Br", fs=10, weight="bold", color=ARROW)

label(ax, 0.585, 0.60, "\u2192", fs=30, color="#111")
species(ax, 0.815, 0.60, "Ar\u2013Pd(II)L\u2082\u2013Br", color="#111", fs=15, weight="bold", bc="#f3e5f5", ec=METAL)
label(ax, 0.815, 0.415, "Pd 형식산화수  0 \u2192 +2   (전자 2개를 내어줌)", fs=11, weight="bold", color=METAL)
label(ax, 0.5, 0.21,
      "\u203b 아이오딘화물(C\u2013I)이 브로민화물(C\u2013Br)보다 훨씬 빨리 끼어든다 \u2192 1단계에서 I만 반응하고 Br은 남는 이유",
      fs=11, style="italic", color="#2e7d32")
legend(ax, 0.5, 0.03)

# ---------------- (3) 상세 3-4: 탈양성자화 + 환원적 제거 ----------------
ax = fig.add_subplot(gs[2]); blank(ax)
label(ax, 0.5, 0.965, "\u3010 상세 \u2462\u2463 \u3011 염기가 N\u2013H를 떼고, 이어서 C\u2013N 결합이 만들어진다",
      fs=13.5, weight="bold", color="#111")
ax.plot([0.535, 0.535], [0.06, 0.90], color="#cfd8dc", lw=1.5, ls="--", zorder=1)

# ===== 3) 탈양성자화 (왼쪽) =====
label(ax, 0.26, 0.885, "\u2462 탈양성자화  deprotonation", fs=12.5, weight="bold", color=METAL)

label(ax, 0.085, 0.645, "Ar\u2013Pd(II)L\u2082", fs=13.5, weight="bold", color="#111")
label(ax, 0.175, 0.645, "\u2014", fs=17, color="#111")
label(ax, 0.218, 0.645, "N", fs=21, weight="bold", color=NU)
charge(ax, 0.218, 0.762, "+", fs=12.5)
label(ax, 0.218, 0.545, "R\u2082", fs=12, color="#111")
label(ax, 0.258, 0.645, "\u2014", fs=17, color="#111")
label(ax, 0.300, 0.645, "H", fs=20, weight="bold", color=EL)
charge(ax, 0.300, 0.762, "\u03b4+", fs=11)

label(ax, 0.428, 0.645, "\u02d0\u02d0O\u2013tBu", fs=17, weight="bold", color=NU)
charge(ax, 0.372, 0.748, "\u2013", fs=12.5)
label(ax, 0.452, 0.542, "염기  (nucleophile)", fs=10.5, weight="bold", color=NU)

epush(ax, (0.376, 0.662), (0.316, 0.668), rad=-0.40)
epush(ax, (0.272, 0.610), (0.226, 0.600), rad=0.42)
label(ax, 0.250, 0.450, "H$^+$만 떼어가고  결합전자는 N에 남는다", fs=10.5, weight="bold", color=ARROW)

label(ax, 0.040, 0.300, "\u2192", fs=22, color="#111", ha="left")
species(ax, 0.300, 0.300, "Ar\u2013Pd(II)L\u2082\u2013NR\u2082   +   HO\u2013tBu",
        color="#111", fs=13, weight="bold", bc="#ffffff", ec="#90a4ae")
label(ax, 0.300, 0.145, "N의 형식전하  +1 \u2192 0   (중성 아미도 리간드가 된다)",
      fs=11, weight="bold", color=NU)

# ===== 4) 환원적 제거 (오른쪽) =====
label(ax, 0.775, 0.885, "\u2463 환원적 제거  reductive elimination", fs=12.5, weight="bold", color=METAL)

label(ax, 0.625, 0.645, "Ar", fs=21, weight="bold", color="#111")
label(ax, 0.667, 0.645, "\u2014", fs=17, color="#111")
label(ax, 0.732, 0.645, "Pd(II)L\u2082", fs=15, weight="bold", color=METAL)
label(ax, 0.804, 0.645, "\u2014", fs=17, color="#111")
label(ax, 0.856, 0.645, "NR\u2082", fs=18, weight="bold", color=NU)

epush(ax, (0.816, 0.608), (0.645, 0.603), rad=0.55)
label(ax, 0.735, 0.448, "Pd\u2013N 결합전자가 Ar의 탄소로 이동\n\u2192 새 C\u2013N 결합 생성",
      fs=10.5, weight="bold", color=ARROW)

label(ax, 0.570, 0.300, "\u2192", fs=22, color="#111", ha="left")
species(ax, 0.795, 0.300, "Ar\u2013NR\u2082  (보티옥세틴)   +   L\u2082Pd(0) 재생",
        color="#2e7d32", fs=13, weight="bold", bc="#e8f5e9", ec="#2e7d32")
label(ax, 0.795, 0.145, "Pd 형식산화수  +2 \u2192 0   (전자 2개를 돌려받아 촉매로 복귀)",
      fs=11, weight="bold", color=METAL)

fig.text(0.5, 0.032,
         "\u2605 핵심:  Pd는 \u2460에서 전자를 내주고(산화) \u2463에서 돌려받아(환원) 원래대로 돌아온다 "
         "\u2014 그래서 촉매량만 있어도 반복된다.",
         ha="center", fontsize=12.5, fontweight="bold", color="#111")

fig.text(0.5, 0.009,
         "※ δ 표기 정정: MOPAC PM7 계산에서 C–Br 탄소는 –0.03, Br은 –0.04 로 δ+ 가 아니다. 탄소를 반응할 수 있게 만드는 것은 전하가 아니라 Pd의 산화적 첨가다.",
         ha="center", fontsize=10.5, fontstyle="italic", color="#b26500")

fig.savefig(OUT, dpi=185, bbox_inches="tight", facecolor="white")
print(f"저장: {OUT}")
