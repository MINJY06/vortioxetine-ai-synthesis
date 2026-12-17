# -*- coding: utf-8 -*-
"""AI 조건 예측과 공정 특허 조건을 나란히 놓은 그림.

보고서 3 절 에 쓰는 그림이다. report/figures/ 에 바로 쓴다.
"""
# -*- coding: utf-8 -*-

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
from rdkit import Chem
from rdkit.Chem import Draw
from rdkit.Chem.Draw import rdMolDraw2D
from PIL import Image
import io

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
NEW = ROOT / "report" / "figures"
NEW.mkdir(exist_ok=True)

TEAL = "#0F7F7F"
RED = "#C0392B"
GREY = "#6B7280"
LBOX = "#F0F4F4"
AMBER = "#B8860B"


def mol_png(smiles, w=380, h=260):
    m = Chem.MolFromSmiles(smiles)
    d = rdMolDraw2D.MolDraw2DCairo(w, h)
    o = d.drawOptions()
    o.clearBackground = False
    o.bondLineWidth = 2
    rdMolDraw2D.PrepareAndDrawMolecule(d, m)
    d.FinishDrawing()
    return Image.open(io.BytesIO(d.GetDrawingText()))


# ────────────────────────────────────────────────────────────
# 그림 A : 조건 예측 vs 공정 특허
# ────────────────────────────────────────────────────────────
def fig_conditions():
    fig = plt.figure(figsize=(12.2, 6.6), dpi=150)
    fig.patch.set_facecolor("white")
    fig.text(0.5, 0.955, "AI 조건 예측과 공정 특허 조건의 대조",
             ha="center", fontsize=19, fontweight="bold")
    fig.text(0.5, 0.908,
             "같은 보고서 안에서 한 단계는 빗나가고 한 단계는 거의 정확히 맞았다",
             ha="center", fontsize=11.5, color=GREY)

    rows = ["촉매", "리간드", "염기", "용매", "온도"]

    panels = [
        dict(x0=0.055, title="1단계  C–S 결합 형성",
             verdict="촉매 금속부터 다름", vcol=RED,
             pred=["Cu", "—", "KOH", "DMF", "170.3 ℃"],
             lit=["Pd₂(dba)₃", "DPEPhos", "KOtBu", "톨루엔", "100 ℃"],
             ok=[False, False, False, False, False],
             src="WO 2007/144005  Ex. 17\nWO 2013/102573 도 Pd 사용"),
        dict(x0=0.535, title="2단계  C–N 커플링 (Buchwald–Hartwig)",
             verdict="5개 항목 모두 일치", vcol=TEAL,
             pred=["Pd(dba)₂", "비스포스핀", "NaOtBu", "톨루엔", "101.5 ℃"],
             lit=["Pd(dba)₂", "rac-BINAP", "NaOtBu", "톨루엔", "100 ℃"],
             ok=[True, True, True, True, True],
             src="WO 2013/102573  Ex. 1·2"),
    ]

    for p in panels:
        ax = fig.add_axes([p["x0"], 0.08, 0.41, 0.78])
        ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")

        ax.add_patch(FancyBboxPatch((0.1, 0.2), 9.8, 9.5,
                     boxstyle="round,pad=0.12,rounding_size=0.25",
                     fc=LBOX, ec="#D5DEDE", lw=1.2))

        ax.text(5.0, 9.15, p["title"], ha="center", fontsize=13.5,
                fontweight="bold", color="#1F2937")
        ax.text(5.0, 8.52, p["verdict"], ha="center", fontsize=12,
                fontweight="bold", color=p["vcol"])

        ax.text(2.55, 7.72, "AI 예측 (ASKCOS 1위)", ha="center",
                fontsize=10.5, fontweight="bold", color="#374151")
        ax.text(7.05, 7.72, "공정 특허 (문헌)", ha="center",
                fontsize=10.5, fontweight="bold", color="#374151")
        ax.plot([0.6, 9.4], [7.42, 7.42], color="#C3CECE", lw=1.1)

        y = 6.72
        for name, a, b, ok in zip(rows, p["pred"], p["lit"], p["ok"]):
            ax.text(0.72, y, name, ha="left", fontsize=10, color=GREY)
            ax.text(3.15, y, a, ha="center", fontsize=11,
                    color="#111827", fontweight="bold")
            ax.text(7.35, y, b, ha="center", fontsize=11,
                    color="#111827", fontweight="bold")
            ax.text(9.08, y, "✓" if ok else "✗", ha="center", va="center",
                    fontsize=14, fontweight="bold",
                    fontname="DejaVu Sans", color=TEAL if ok else RED)
            y -= 1.05

        ax.plot([0.6, 9.4], [1.42, 1.42], color="#C3CECE", lw=1.1)
        ax.text(5.0, 0.88, p["src"], ha="center", fontsize=9.3,
                color=GREY, linespacing=1.5)

    fig.text(0.5, 0.022,
             "온도 차이는 1단계 70.3 ℃, 2단계 1.5 ℃.  "
             "WO 2013/102573 은 \"팔라듐 촉매 없이는 생성물이 만들어지지 않는다\"고 명시한다.",
             ha="center", fontsize=9.8, color=GREY)
    f = str(NEW / "fig_conditions_vs_patent.png")
    fig.savefig(f, dpi=150, facecolor="white"); plt.close(fig)
    return f


if __name__ == "__main__":
    fig_conditions()
