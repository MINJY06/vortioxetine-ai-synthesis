# -*- coding: utf-8 -*-
"""학습된 아민(4-메틸아닐린)과 보티옥세틴에 필요한 아민(피페라진) 구조 비교.

보고서용: 수율 모델의 적용범위를 '아민 종류'로 설명하는 그림.
"""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager, rcParams
from rdkit import Chem
from rdkit.Chem import Draw, AllChem

sys.stdout.reconfigure(encoding="utf-8")
for f in ("Malgun Gothic", "NanumGothic", "Gulim"):
    if any(f == x.name for x in font_manager.fontManager.ttflist):
        rcParams["font.family"] = f
        break
rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "report" / "figures" / "fig_amine_scope.png"

PANELS = [
    ("Cc1ccc(N)cc1", "4-메틸아닐린", "학습 데이터의 유일한 아민",
     ["N이 벤젠고리에 직접 붙음", "NH2 (수소 2개)", "방향족 1차 아민"], "#2e7d32"),
    ("C1CNCCN1", "피페라진", "보티옥세틴에 필요한 아민",
     ["N이 포화고리 안에 있음", "NH (수소 1개) x 2개", "지방족 2차 아민"], "#c62828"),
]

fig, axes = plt.subplots(1, 2, figsize=(6.0, 3.55), dpi=300)
for ax, (smi, name, role, bullets, color) in zip(axes, PANELS):
    mol = Chem.MolFromSmiles(smi)
    AllChem.Compute2DCoords(mol)
    img = Draw.MolToImage(mol, size=(420, 300))
    ax.imshow(img)
    ax.axis("off")
    ax.set_title(f"{name}\n{role}", fontsize=7.6, color=color, fontweight="bold", pad=6)
    ax.text(0.5, -0.05, "\n".join("· " + b for b in bullets), transform=ax.transAxes,
            ha="center", va="top", fontsize=7.2, linespacing=1.6)
    for s in ("left", "right", "top", "bottom"):
        ax.spines[s].set_visible(True)
        ax.spines[s].set_color(color)
        ax.spines[s].set_linewidth(2.5)
    ax.set_frame_on(True)

fig.suptitle("수율 예측 AI가 배운 아민 vs 우리가 쓸 아민", fontsize=10.5, fontweight="bold", y=0.985)
fig.text(0.5, 0.025,
         "둘 다 '아민'이지만 질소의 환경이 완전히 다르다. 수율 모델(YieldBERT/DRFP)은 왼쪽 한 종류만 학습했다.",
         ha="center", fontsize=7.2, color="#444")
fig.tight_layout(rect=[0, 0.26, 1, 0.93])
fig.savefig(OUT, dpi=300, facecolor="white")
print(f"저장: {OUT}")
