# -*- coding: utf-8 -*-
"""보티옥세틴 공정 경로 3 종과 AI 예측 경로의 대조.

보고서 2 절 에 쓰는 그림이다. report/figures/ 에 바로 쓴다.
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
# 그림 B : 경로 분해 비교
# ────────────────────────────────────────────────────────────
def fig_routes():
    inter = "Cc1ccc(Sc2ccccc2Br)c(C)c1"
    vort = "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1"
    anil = "Cc1ccc(Sc2ccccc2N)c(C)c1"

    fig = plt.figure(figsize=(13.0, 8.6), dpi=150)
    fig.patch.set_facecolor("white")
    fig.text(0.5, 0.963, "보티옥세틴 공정 경로 3종과 AI 예측 경로의 대조",
             ha="center", fontsize=19, fontweight="bold")
    fig.text(0.5, 0.925,
             "AiZynthFinder 가 찾은 분해는 WO 2013/102573 과 같고, 금속을 쓰지 않는 경로는 찾지 못했다",
             ha="center", fontsize=11.5, color=GREY)

    bands = [
        dict(y=0.625, h=0.265, tag="WO 2013/102573", tagc=TEAL,
             badge="AI 예측 rank 6 과 같은 분해", badgec=TEAL,
             mols=["Sc1ccccc1Br", "Cc1ccc(I)c(C)c1", inter, vort],
             labs=["2-브로모티오페놀", "1-요오도-2,4-\n다이메틸벤젠",
                   "싸이오에터 중간체", "보티옥세틴"],
             mid="Pd(dba)₂ / rac-BINAP\nNaOtBu, 톨루엔, 100 ℃",
             note="원팟 3성분 반응 · HBr염 77.1–84.3 %  (Ex. 1~3)"),
        dict(y=0.345, h=0.265, tag="WO 2007/144005", tagc="#7C5CBF",
             badge="같은 중간체, 다른 조합", badgec="#7C5CBF",
             mols=["Cc1ccc(S)c(C)c1", "Brc1ccccc1I", inter, vort],
             labs=["2,4-다이메틸\n티오페놀", "2-브로모\n아이오도벤젠",
                   "싸이오에터 중간체", "보티옥세틴"],
             mid="Pd₂(dba)₃ / DPEPhos\nKOtBu, 톨루엔, 100 ℃",
             note="중간체 분리 후 2단계 · 같은 특허 Ex. 4 에서 81.5 %"),
        dict(y=0.065, h=0.265, tag="Synthesis 2015, 47, 1387", tagc=RED,
             badge="25개 경로에 없음", badgec=RED,
             mols=[None, anil, None, vort],
             labs=["", "아닐린 중간체", "", "보티옥세틴"],
             mid="",
             note="친핵성 치환 → 접촉 수소화 → 고리화 · 피페라진을 사 오지 않으므로 ZINC 재고 탐색에서 제외됨"),
    ]

    for b in bands:
        ax = fig.add_axes([0.03, b["y"], 0.94, b["h"]])
        ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
        ax.add_patch(FancyBboxPatch((0.5, 2), 99, 96,
                     boxstyle="round,pad=0.4,rounding_size=1.5",
                     fc="#FAFBFB", ec="#DCE3E3", lw=1.2))
        ax.add_patch(FancyBboxPatch((1.6, 78), 20, 15,
                     boxstyle="round,pad=0.3,rounding_size=1.2",
                     fc=b["tagc"], ec="none"))
        ax.text(11.6, 85.5, b["tag"], ha="center", va="center",
                fontsize=10.2, fontweight="bold", color="white")
        ax.text(24.5, 85.5, b["badge"], ha="left", va="center",
                fontsize=10.8, fontweight="bold", color=b["badgec"])
        ax.text(98, 6.5, b["note"], ha="right", va="center",
                fontsize=9.2, color=GREY)

        xs = [10, 30, 58, 85]
        for x, sm, lb in zip(xs, b["mols"], b["labs"]):
            if sm is None:
                continue
            img = mol_png(sm, 420, 300)
            ax.imshow(np.asarray(img), extent=(x - 11, x + 11, 24, 76),
                      aspect="auto", zorder=3)
            ax.text(x, 18.5, lb, ha="center", va="top", fontsize=9.6,
                    color="#1F2937", linespacing=1.35)

        if b["mols"][0] is not None:
            ax.text(20, 50, "+", ha="center", va="center",
                    fontsize=17, color=GREY)
            ax.add_patch(FancyArrowPatch((40, 50), (47, 50),
                         arrowstyle="-|>", mutation_scale=18,
                         color=TEAL, lw=2.4))
            ax.add_patch(FancyArrowPatch((69, 50), (76, 50),
                         arrowstyle="-|>", mutation_scale=18,
                         color=TEAL, lw=2.4))
            ax.text(72.5, 60, "피페라진", ha="center", fontsize=9, color=GREY)
            ax.text(43.5, 64, b["mid"], ha="center", va="bottom",
                    fontsize=8.9, color="#374151", linespacing=1.4)
        else:
            ax.add_patch(FancyArrowPatch((44, 50), (72, 50),
                         arrowstyle="-|>", mutation_scale=18,
                         color=TEAL, lw=2.4))
            ax.text(58, 57, "피페라진 고리를 직접 형성", ha="center",
                    va="bottom", fontsize=9.6, fontweight="bold",
                    color="#374151")
            ax.text(58, 40, "팔라듐·구리 촉매를 쓰지 않는다", ha="center",
                    va="top", fontsize=9, color=GREY)

    f = str(NEW / "fig_routes_literature.png")
    fig.savefig(f, dpi=150, facecolor="white"); plt.close(fig)
    return f


if __name__ == "__main__":
    fig_routes()
