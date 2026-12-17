# -*- coding: utf-8 -*-
"""HOMO / LUMO 에너지 자리를 그려 '전자가 어디서 어디로 가는가'를 한 장으로 보인다.

왼쪽은 전자를 내주는 쪽(친핵체)의 HOMO, 오른쪽은 받는 쪽(친전자체)의 LUMO 다.
둘 사이 간격이 좁을수록 전자가 넘어가기 쉽다. 단계별로 두 칸을 나란히 둬서
1단계와 2단계가 왜 난이도가 다른지 눈으로 비교하게 했다.

입력: results/frontier_20261216/mopac_frontier.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mol_common import full_axes, place_mol, TARGET, INTER, STOCK, GREY  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "results/frontier_20261216/mopac_frontier.json"
OUTFILE = ROOT / "report" / "figures" / "fig_frontier_homo_lumo.png"

f = json.loads(DATA.read_text(encoding="utf-8"))

STEPS = [
    {"title": "1단계  C–S 결합 형성",
     "donor": "thiolate", "donor_name": "티올레이트 음이온",
     "acceptor": "aryl_iodide", "acceptor_name": "1-요오도-2,4-다이메틸벤젠",
     "donor_color": STOCK, "acceptor_color": STOCK},
    {"title": "2단계  C–N 커플링",
     "donor": "piperazine", "donor_name": "피페라진",
     "acceptor": "intermediate", "acceptor_name": "브로모 싸이오에터 중간체",
     "donor_color": STOCK, "acceptor_color": INTER},
]

# 두 칸의 에너지 축을 같은 눈금으로 둬야 비교가 된다
vals = []
for s in STEPS:
    vals += [f[s["donor"]]["homo_ev"], f[s["acceptor"]]["lumo_ev"]]
LO, HI = min(vals) - 1.6, max(vals) + 1.6


def ev_to_y(e, y0, y1):
    return y0 + (e - LO) / (HI - LO) * (y1 - y0)


def share_text(entries, n=2):
    return ", ".join(f"{d['atom'].split('(')[0]} {d['share']:.0%}" for d in entries[:n])


FIG_W, FIG_H = 6.0, 3.70        # 글자를 화살표에서 밀어낼 때 가로세로 비를 맞추는 데 쓴다


def curve_label_xy(sx, sy, ex, ey, rad, inches=0.25):
    """arc3 화살표 옆에 글자를 놓을 자리. 화살표 위에 겹쳐 쓰면 둘 다 안 읽힌다.

    matplotlib 의 arc3 는 양 끝을 잇는 직선의 중점에서 (rad*dy, -rad*dx) 만큼
    치우친 곳을 조절점으로 쓴다. 곡선 자체의 중점은 그 절반만큼 치우친 자리다.
    글자는 거기서 '화살표가 부푼 쪽'으로 한 번 더 밀어낸다. 가로세로 눈금 길이가
    다르므로 인치로 바꿔서 밀어야 양쪽 칸이 같은 간격으로 보인다.
    """
    import math
    dx, dy = ex - sx, ey - sy
    mx, my = (sx + ex) / 2 + rad * dy / 2, (sy + ey) / 2 - rad * dx / 2
    ox, oy = -dy * FIG_W, dx * FIG_H          # 부푼 쪽 방향 (rad < 0 기준)
    n = math.hypot(ox, oy) or 1.0
    return mx + inches * ox / n / FIG_W, my + inches * oy / n / FIG_H


fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=300)
ax = full_axes(fig)
fig.patch.set_facecolor("white")

# 그림 위쪽에는 글자가 세 줄 겹쳐 있다. 큰 제목, 한 줄 요약, 칸 제목이다. 세 줄 모두
# 세로 기준을 가운데로 못 박고 자리를 떼어 놓는다. 기준을 적지 않으면 matplotlib 은
# 글자 밑선을 그 자리에 두므로, 줄 높이만큼 위로 번져 윗줄을 침범한다. 실제로 그랬다.
Y_TITLE, Y_LEAD, Y_STEP = 0.962, 0.908, 0.855

ax.text(0.5, Y_TITLE, "전자를 내주는 궤도(HOMO)와 받는 궤도(LUMO)  —  MOPAC PM7",
        ha="center", va="center", fontsize=10.5, fontweight="bold")

# 에너지 축이 차지하는 세로 범위. 2 단계 HOMO 가 -8.82 eV 로 축 맨 아래에 붙기 때문에
# Y0 를 더 올려야 그 아래 붙는 두 줄("HOMO ...", 원자 기여도)이 분자 그림을 덮지 않는다.
Y0, Y1 = 0.315, 0.80

for k, s in enumerate(STEPS):
    x0 = 0.05 + k * 0.5          # 칸의 왼쪽
    xd, xa = x0 + 0.11, x0 + 0.33   # 주는 쪽 / 받는 쪽 기둥 위치
    d, a = f[s["donor"]], f[s["acceptor"]]

    ax.text(x0 + 0.22, Y_STEP, s["title"], ha="center", va="center", fontsize=7.4,
            fontweight="bold", color="#1f2937")

    # 에너지 축
    ax.plot([x0 + 0.015, x0 + 0.015], [Y0, Y1], color="#9ca3af", lw=1.2)
    for e in range(int(LO) + 1, int(HI) + 1, 2):
        y = ev_to_y(e, Y0, Y1)
        ax.plot([x0 + 0.005, x0 + 0.015], [y, y], color="#9ca3af", lw=1.0)
        ax.text(x0 - 0.002, y, f"{e}", ha="right", va="center", fontsize=7.2, color="#6b7280")
    ax.text(x0 + 0.015, Y1 + 0.028, "eV", ha="center", va="center",
            fontsize=7.2, color="#6b7280")

    yh = ev_to_y(d["homo_ev"], Y0, Y1)
    yl = ev_to_y(a["lumo_ev"], Y0, Y1)

    # HOMO 준위 (전자 두 개를 화살표로 표시)
    ax.plot([xd - 0.055, xd + 0.055], [yh, yh], color="#b91c1c", lw=3.0, solid_capstyle="round")
    ax.annotate("", xy=(xd - 0.012, yh + 0.028), xytext=(xd - 0.012, yh - 0.028),
                arrowprops=dict(arrowstyle="-|>", color="#b91c1c", lw=1.3))
    ax.annotate("", xy=(xd + 0.012, yh - 0.028), xytext=(xd + 0.012, yh + 0.028),
                arrowprops=dict(arrowstyle="-|>", color="#b91c1c", lw=1.3))
    ax.text(xd, yh - 0.052, f"HOMO  {d['homo_ev']:+.2f} eV",
            ha="center", fontsize=7.2, color="#b91c1c", fontweight="bold")
    ax.text(xd, yh - 0.082, share_text(d["homo_atoms"]),
            ha="center", fontsize=7.2, color="#7f1d1d")

    # LUMO 준위 (비어 있다)
    ax.plot([xa - 0.055, xa + 0.055], [yl, yl], color="#1d4ed8", lw=3.0,
            solid_capstyle="round", linestyle=(0, (5, 2)))
    ax.text(xa, yl + 0.035, f"LUMO  {a['lumo_ev']:+.2f} eV",
            ha="center", fontsize=7.2, color="#1d4ed8", fontweight="bold")
    ax.text(xa, yl + 0.065, share_text(a["lumo_atoms"]),
            ha="center", fontsize=7.2, color="#1e3a8a")

    # 전자가 넘어가는 방향
    gap = a["lumo_ev"] - d["homo_ev"]
    rad = -0.22
    ax.annotate("", xy=(xa - 0.058, yl), xytext=(xd + 0.058, yh),
                arrowprops=dict(arrowstyle="-|>", color="#15803d", lw=2.2,
                                connectionstyle=f"arc3,rad={rad}"))
    gx, gy = curve_label_xy(xd + 0.058, yh, xa - 0.058, yl, rad)
    ax.text(gx, gy, f"간격 {gap:.2f} eV",
            ha="center", va="center", fontsize=7.2, color="#15803d", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white",
                      edgecolor="none", alpha=0.92), zorder=50)

    # 분자 그림과 이름표
    place_mol(ax, f[s["donor"]]["smiles"], xd, 0.150, width_pt=58, render=(560, 420))
    ax.text(xd, 0.012, s["donor_name"], ha="center", fontsize=7.2,
            color=s["donor_color"], fontweight="bold")
    place_mol(ax, f[s["acceptor"]]["smiles"], xa, 0.150, width_pt=58, render=(560, 420))
    ax.text(xa, 0.012, s["acceptor_name"], ha="center", fontsize=7.2,
            color=s["acceptor_color"], fontweight="bold")

ax.plot([0.5, 0.5], [0.04, 0.885], color="#d1d5db", lw=1.0)

g1 = f["aryl_iodide"]["lumo_ev"] - f["thiolate"]["homo_ev"]
g2 = f["intermediate"]["lumo_ev"] - f["piperazine"]["homo_ev"]
ax.text(0.5, Y_LEAD,
        f"1단계 간격 {g1:.2f} eV < 2단계 간격 {g2:.2f} eV  →  전자가 넘어가기는 1단계가 훨씬 쉽다",
        ha="center", va="center", fontsize=7.2, color="#374151")

fig.savefig(OUTFILE, dpi=300, facecolor="white")
plt.close(fig)
print("그림:", OUTFILE)
print(f"1단계 HOMO-LUMO 간격 {g1:.3f} eV / 2단계 {g2:.3f} eV")
