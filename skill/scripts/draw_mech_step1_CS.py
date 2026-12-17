# -*- coding: utf-8 -*-
"""1단계 C-S 커플링(Cu 촉매 Ullmann 티오에터화) 메커니즘.
촉매 사이클 + 전자 이동 화살표 + nucleophile/electrophile + 형식전하."""
import sys
from pathlib import Path
import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mech_common import (blank, species, label, cyc_arrow, epush, charge, legend,
                         NU, EL, ARROW, METAL, GREY)

sys.stdout.reconfigure(encoding="utf-8")
OUT = Path(__file__).resolve().parents[2] / "report" / "figures" / "fig_mech_step1_CS.png"
CU = "#b26500"   # 구리색

fig = plt.figure(figsize=(12.5, 16.6))
gs = fig.add_gridspec(3, 1, height_ratios=[1.34, 0.70, 0.96], hspace=0.14)
fig.suptitle("1단계  C\u2013S 커플링 (Cu 촉매 Ullmann 티오에터화) 메커니즘",
             fontsize=18, fontweight="bold", y=0.975)
fig.text(0.5, 0.952,
         "2\u2013브로모티오페놀  +  2,4\u2013다이메틸아이오도벤젠  \u2192  티오에터      촉매 Cu(I),  염기 KOH,  DMF 170\u2103",
         ha="center", fontsize=12, color=GREY)

# ---------------- (1) 촉매 사이클 ----------------
ax = fig.add_subplot(gs[0]); blank(ax)
label(ax, 0.5, 0.975, "\u3010 촉매 사이클 \u3011  Cu는 1가 \u2194 3가를 오가며 재생된다", fs=14, weight="bold", color="#111")
label(ax, 0.115, 0.645, "\u2193 사이클로 투입", fs=10.5, weight="bold", color=NU)
cx, cy, r = 0.56, 0.44, 0.275

# 사이클 진입 전 산-염기 단계
species(ax, 0.115, 0.775, "ArS\u2013H  +  $^-$OH\n\u2193\nArS$^-$  +  H\u2082O",
        color=NU, fs=12.5, weight="bold", bc="#e3f2fd", ec=NU)
label(ax, 0.105, 0.572, "\u2460 티올레이트 생성\n(산\u2013염기 반응)", fs=11, weight="bold", color=NU)

species(ax, cx, cy + r, "Cu(I)X\n활성 촉매", color=CU, fs=13, weight="bold", bc="#fff3e0", ec=CU)
species(ax, cx + r + 0.085, cy - r * 0.62, "ArS\u2013Cu(I)\n구리 티올레이트", color="#111", fs=12, bc="#ffffff")
species(ax, cx - r - 0.085, cy - r * 0.62, "[ Ar\u2032\u2013Cu(III)(SAr)\u2013I ]\n삼가 구리 중간체", color="#111", fs=12, bc="#ffffff")

for a, b in ((90, 330), (330, 210), (210, 90)):
    cyc_arrow(ax, cx, cy, r, a, b, color=CU, shrink=62)

label(ax, cx + 0.300, cy + 0.175, "\u2461 리간드 교환", fs=11.5, weight="bold", color=CU)
label(ax, cx + 0.300, cy + 0.108, "+ ArS$^-$,  \u2013 X$^-$", fs=11, color=NU)
label(ax, cx, cy - r - 0.090, "\u2462 산화적 첨가   + Ar\u2032\u2013I", fs=11.5, weight="bold", color=CU)
label(ax, cx, cy - r - 0.150, "Cu 산화수  +1 \u2192 +3", fs=11, color=EL)
label(ax, cx - 0.250, cy + 0.300, "\u2463 환원적 제거", fs=11.5, weight="bold", color=CU)
label(ax, cx - 0.250, cy + 0.240, "\u2013 Ar\u2032\u2013S\u2013Ar (생성물)", fs=11, weight="bold", color="#2e7d32")

label(ax, cx, cy + 0.035, "Cu 산화수", fs=12, weight="bold", color=CU)
label(ax, cx, cy - 0.025, "+1 \u2192 +3 \u2192 +1", fs=14, weight="bold", color=CU)



# ---------------- (2) 상세: 티올레이트 생성 ----------------
ax = fig.add_subplot(gs[1]); blank(ax)
label(ax, 0.5, 0.95, "\u3010 상세 \u2460 \u3011 염기가 S\u2013H를 떼어 강한 친핵체(티올레이트)를 만든다",
      fs=13.5, weight="bold", color="#111")

label(ax, 0.105, 0.615, "Ar", fs=20, weight="bold", color="#111")
label(ax, 0.150, 0.615, "\u2014", fs=17, color="#111")
label(ax, 0.192, 0.615, "S", fs=22, weight="bold", color=NU)
label(ax, 0.192, 0.730, "\u02d0\u02d0", fs=15, weight="bold", color=NU)
label(ax, 0.234, 0.615, "\u2014", fs=17, color="#111")
label(ax, 0.276, 0.615, "H", fs=20, weight="bold", color=EL)
charge(ax, 0.276, 0.745, "\u03b4+", fs=11)

label(ax, 0.400, 0.615, "\u02d0\u02d0O\u2013H", fs=18, weight="bold", color=NU)
charge(ax, 0.352, 0.735, "\u2013", fs=12.5)
label(ax, 0.405, 0.505, "염기 (nucleophile)", fs=10.5, weight="bold", color=NU)

epush(ax, (0.352, 0.632), (0.292, 0.638), rad=-0.40)
epush(ax, (0.248, 0.580), (0.200, 0.570), rad=0.42)
label(ax, 0.228, 0.410, "H$^+$만 떼어가고  결합전자는 S에 남는다", fs=10.5, weight="bold", color=ARROW)
label(ax, 0.228, 0.310, "PM7 계산:  H +0.17 (δ+ 맞음),  S –0.11 → –0.74", fs=9.8, color=GREY)

label(ax, 0.530, 0.615, "\u2192", fs=26, color="#111")
label(ax, 0.655, 0.615, "Ar\u2013S", fs=20, weight="bold", color=NU)
charge(ax, 0.712, 0.700, "\u2013", fs=13)
label(ax, 0.790, 0.615, "+   H\u2013O\u2013H", fs=16, weight="bold", color="#111")
label(ax, 0.700, 0.455, "티올레이트 \u2014 S의 형식전하 0 \u2192 \u20131\n매우 강한 nucleophile이 된다", fs=11,
      weight="bold", color=NU)
legend(ax, 0.5, 0.06)

# ---------------- (3) 상세: 산화적 첨가 + 환원적 제거 ----------------
ax = fig.add_subplot(gs[2]); blank(ax)
label(ax, 0.5, 0.965, "\u3010 상세 \u2462\u2463 \u3011 Cu가 C\u2013I 사이로 끼어든 뒤, C\u2013S 결합을 만들고 빠져나온다",
      fs=13.5, weight="bold", color="#111")
ax.plot([0.515, 0.515], [0.06, 0.90], color="#cfd8dc", lw=1.5, ls="--", zorder=1)

# --- 산화적 첨가 ---
label(ax, 0.245, 0.885, "\u2462 산화적 첨가  oxidative addition", fs=12.5, weight="bold", color=CU)
label(ax, 0.075, 0.650, "ArS\u2013Cu", fs=15, weight="bold", color=CU)
label(ax, 0.140, 0.700, "I", fs=11, weight="bold", color=CU)
label(ax, 0.152, 0.620, "\u02d0\u02d0", fs=14, weight="bold", color=NU)
label(ax, 0.082, 0.520, "nucleophile", fs=10.5, weight="bold", color=NU)

label(ax, 0.280, 0.650, "Ar\u2032", fs=19, weight="bold", color="#111")
label(ax, 0.330, 0.650, "\u2014", fs=17, color="#111")
label(ax, 0.372, 0.650, "I", fs=19, weight="bold", color="#111")
label(ax, 0.252, 0.752, "C –0.12", fs=10, weight="bold", color=GREY)
label(ax, 0.400, 0.752, "I –0.03", fs=10, weight="bold", color=GREY)
label(ax, 0.280, 0.515, "electrophile 역할\n(전하는 δ+ 가 아님)", fs=9.8, weight="bold", color=EL)

epush(ax, (0.168, 0.672), (0.252, 0.690), rad=-0.42)
epush(ax, (0.334, 0.608), (0.380, 0.572), rad=0.45)
label(ax, 0.250, 0.405, "Cu의 전자쌍 \u2192 탄소,  C\u2013I 결합전자 \u2192 I", fs=10.5, weight="bold", color=ARROW)

label(ax, 0.040, 0.270, "\u2192", fs=22, color="#111", ha="left")
species(ax, 0.280, 0.270, "[ Ar\u2032\u2013Cu(III)(SAr)\u2013I ]", color="#111", fs=13, weight="bold",
        bc="#fff3e0", ec=CU)
label(ax, 0.280, 0.135, "Cu 형식산화수  +1 \u2192 +3", fs=11, weight="bold", color=CU)

# --- 환원적 제거 ---
label(ax, 0.765, 0.885, "\u2463 환원적 제거  reductive elimination", fs=12.5, weight="bold", color=CU)
label(ax, 0.605, 0.650, "Ar\u2032", fs=19, weight="bold", color="#111")
label(ax, 0.650, 0.650, "\u2014", fs=17, color="#111")
label(ax, 0.712, 0.650, "Cu(III)", fs=15, weight="bold", color=CU)
label(ax, 0.775, 0.650, "\u2014", fs=17, color="#111")
label(ax, 0.820, 0.650, "SAr", fs=18, weight="bold", color=NU)
label(ax, 0.712, 0.745, "I", fs=12, weight="bold", color=CU)

epush(ax, (0.788, 0.615), (0.625, 0.610), rad=0.55)
label(ax, 0.715, 0.455, "Cu\u2013S 결합전자가 Ar\u2032의 탄소로 이동\n\u2192 새 C\u2013S 결합 생성", fs=10.5,
      weight="bold", color=ARROW)

label(ax, 0.555, 0.270, "\u2192", fs=22, color="#111", ha="left")
species(ax, 0.785, 0.270, "Ar\u2032\u2013S\u2013Ar  (티오에터)   +   Cu(I)X 재생",
        color="#2e7d32", fs=12.5, weight="bold", bc="#e8f5e9", ec="#2e7d32")
label(ax, 0.785, 0.135, "Cu 형식산화수  +3 \u2192 +1", fs=11, weight="bold", color=CU)

fig.text(0.5, 0.046,
         "\u2605 선택성:  C\u2013I가 C\u2013Br보다 훨씬 빨리 끼어들어 \u2014 분자에 Br이 있어도 건드리지 않는다. "
         "그 Br이 2단계의 반응 자리가 된다.",
         ha="center", fontsize=12.5, fontweight="bold", color="#2e7d32")
fig.text(0.5, 0.026,
         "\u203b Ullmann 반응의 메커니즘은 아직 논쟁 중이다. 위 Cu(I)/Cu(III) 경로 외에 단일전자이동(SET), "
         "\u03c3\u2013결합 메타세시스 경로도 제안되어 있다.",
         ha="center", fontsize=10.5, fontstyle="italic", color=GREY)

fig.text(0.5, 0.005,
         "※ δ 표기 정정: MOPAC PM7 계산에서 C–I 탄소는 –0.12, I는 –0.03 으로 전하가 거의 치우치지 않는다. 이 반응은 전하가 끌어당겨서가 아니라 Cu가 약한 C–I 결합에 끼어들어 시작된다.",
         ha="center", fontsize=10.5, fontstyle="italic", color="#b26500")

fig.savefig(OUT, dpi=185, bbox_inches="tight", facecolor="white")
print(f"저장: {OUT}")
