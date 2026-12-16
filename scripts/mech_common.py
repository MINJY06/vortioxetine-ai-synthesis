# -*- coding: utf-8 -*-
"""메커니즘 그림 공용 유틸: 화학종 상자, 촉매 사이클 화살표, 전자 이동 곡선 화살표."""
import matplotlib
matplotlib.use("Agg")
import numpy as np
from matplotlib import font_manager, rcParams
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

for _f in ("Malgun Gothic", "NanumGothic", "Gulim"):
    if any(_f == x.name for x in font_manager.fontManager.ttflist):
        rcParams["font.family"] = _f
        break
rcParams["axes.unicode_minus"] = False

NU = "#1565c0"      # nucleophile  (파랑)
EL = "#c62828"      # electrophile (빨강)
ARROW = "#d32f2f"   # 전자 이동 화살표
METAL = "#6a1b9a"   # 금속
GREY = "#555555"


def blank(ax):
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")


def species(ax, x, y, text, color="#111111", fs=12, box=True, bc="#ffffff", ec="#90a4ae", weight="normal"):
    """화학종 하나를 상자에 담아 표시."""
    t = ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=color,
                zorder=5, fontweight=weight, linespacing=1.5)
    if box:
        t.set_bbox(dict(boxstyle="round,pad=0.42", fc=bc, ec=ec, lw=1.4))
    return t


def label(ax, x, y, text, color=GREY, fs=10, ha="center", va="center", weight="normal", style="normal"):
    ax.text(x, y, text, ha=ha, va=va, fontsize=fs, color=color, zorder=6,
            fontweight=weight, fontstyle=style, linespacing=1.45)


def cyc_arrow(ax, cx, cy, r, a_from, a_to, color=METAL, lw=2.6, shrink=26):
    """촉매 사이클의 원호 화살표. 각도는 도(degree), 반시계가 +."""
    a1, a2 = np.radians(a_from), np.radians(a_to)
    p1 = (cx + r * np.cos(a1), cy + r * np.sin(a1))
    p2 = (cx + r * np.cos(a2), cy + r * np.sin(a2))
    d = (a_to - a_from) % 360
    rad = 0.30 if d < 180 else -0.30      # 짧은 쪽으로 휘게
    ax.add_patch(FancyArrowPatch(p1, p2, connectionstyle=f"arc3,rad={rad}",
                                 arrowstyle="-|>", mutation_scale=22, lw=lw,
                                 color=color, shrinkA=shrink, shrinkB=shrink, zorder=3))


def epush(ax, p1, p2, rad=0.45, color=ARROW, lw=2.0, ms=17, ls="-"):
    """전자쌍 이동(curly arrow). p1: 전자쌍 출발, p2: 도착."""
    ax.add_patch(FancyArrowPatch(p1, p2, connectionstyle=f"arc3,rad={rad}",
                                 arrowstyle="-|>", mutation_scale=ms, lw=lw,
                                 color=color, linestyle=ls,
                                 shrinkA=2, shrinkB=2, zorder=8))


def charge(ax, x, y, sign, fs=13):
    """형식전하를 동그라미로 표시."""
    c = "#c62828" if sign.strip() in ("+", "\u03b4+") else "#1565c0"
    ax.text(x, y, sign, ha="center", va="center", fontsize=fs, color=c, zorder=9,
            fontweight="bold",
            bbox=dict(boxstyle="circle,pad=0.16", fc="#ffffff", ec=c, lw=1.3))


def legend(ax, x=0.5, y=0.02):
    items = [("\u25cf nucleophile (\uc804\uc790\ub97c \uc8fc\ub294 \ucabd)", NU),
             ("\u25cf electrophile (\uc804\uc790\ub97c \ubc1b\ub294 \ucabd)", EL),
             ("\u2192 \uc804\uc790\uc30d \uc774\ub3d9(\ud654\uc0b4\ud45c)", ARROW)]
    xs = np.linspace(x - 0.30, x + 0.30, len(items))
    for xi, (t, c) in zip(xs, items):
        ax.text(xi, y, t, ha="center", va="bottom", fontsize=10.5, color=c, fontweight="bold")
