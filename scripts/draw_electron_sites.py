# -*- coding: utf-8 -*-
"""어느 원자가 전자를 내주고 어느 원자가 받는가 - MOPAC PM7 부분전하로 표시.

숫자는 전부 results/charges_20261216/mopac_charges.json 에서 읽어온 계산값이다.
"""
import io
import json
import sys
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
from PIL import Image
from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit.Chem.Draw import rdMolDraw2D

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mol_common import full_axes, trim_white, GREY

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures" / "fig_electron_sites.png"
Q = json.loads((ROOT / "results" / "charges_20261216" / "mopac_charges.json")
               .read_text(encoding="utf-8"))

RICH = (1.00, 0.68, 0.68)      # 전자 풍부 (음전하)  - 빨강
POOR = (0.70, 0.80, 1.00)      # 전자 부족 (양전하)  - 파랑
RICH_T, POOR_T = "#c62828", "#1565c0"


def q(key, idx):
    return Q[key]["charges"][idx]["charge"]


def draw(smi, notes, highlights, size=(620, 470), addH_on=None):
    mol = Chem.MolFromSmiles(smi)
    if addH_on is not None:          # 수소를 명시해야 전하를 표시할 수 있다
        mol = Chem.AddHs(mol, onlyOnAtoms=list(addH_on))
    AllChem.Compute2DCoords(mol)
    for idx, txt in notes.items():
        mol.GetAtomWithIdx(idx).SetProp("atomNote", txt)
    d = rdMolDraw2D.MolDraw2DCairo(*size)
    o = d.drawOptions()
    o.annotationFontScale = 1.05
    o.bondLineWidth = 2
    rdMolDraw2D.PrepareAndDrawMolecule(
        d, mol, highlightAtoms=list(highlights), highlightAtomColors=highlights)
    d.FinishDrawing()
    return trim_white(Image.open(io.BytesIO(d.GetDrawingText())))


FIG_W, FIG_H = 15.0, 15.8
fig = plt.figure(figsize=(FIG_W, FIG_H), facecolor="white")
ax = full_axes(fig)
AXW, AXH = FIG_W * 72.0, FIG_H * 72.0


def put(img, x, y, width_pt):
    zoom = width_pt / img.size[0]
    ax.add_artist(AnnotationBbox(OffsetImage(img, zoom=zoom), (x, y),
                                 xycoords="axes fraction", frameon=False, pad=0.0))
    return (width_pt / 2 + 3) / AXW, (img.size[1] * zoom / 2 + 3) / AXH


def band_title(y, n, text, color):
    ax.text(0.018, y, n, transform=ax.transAxes, ha="left", va="center",
            fontsize=15, fontweight="bold", color=color)
    ax.text(0.052, y, text, transform=ax.transAxes, ha="left", va="center",
            fontsize=14.5, fontweight="bold", color="#222222")


def note(ax_x, ax_y, body, edge):
    ax.text(ax_x, ax_y, body, transform=ax.transAxes, ha="center", va="center",
            fontsize=12.2, color="#2b2b2b", linespacing=1.95,
            bbox=dict(boxstyle="round,pad=0.75", facecolor="white",
                      edgecolor=edge, linewidth=1.8))


def arrow(x0, x1, y):
    ax.add_patch(FancyArrowPatch((x0, y), (x1, y), transform=ax.transAxes,
                                 arrowstyle="-|>", mutation_scale=24, lw=2.8,
                                 color="#333333"))


# ===================== A. 티올 -> 티올레이트 =====================
band_title(0.930, "A", "염기가 S–H의 수소를 떼면 S가 전자를 내줄 수 있게 된다", RICH_T)

imgA1 = draw("Sc1ccccc1Br",
             {0: f"{q('thiophenol',0):+.2f}", 8: f"{q('thiophenol',8):+.2f}"},
             {0: RICH, 8: POOR}, addH_on=[0])
put(imgA1, 0.130, 0.830, 190)
ax.text(0.130, 0.753, "2-브로모티오페놀", transform=ax.transAxes, ha="center",
        va="top", fontsize=12, fontweight="bold", color="#333333")
ax.text(0.130, 0.731, "S 전하 –0.11  /  H 전하 +0.17", transform=ax.transAxes,
        ha="center", va="top", fontsize=10.5, color="#666666")

arrow(0.245, 0.355, 0.830)
ax.text(0.300, 0.852, "KOH", transform=ax.transAxes, ha="center", va="bottom",
        fontsize=12.5, fontweight="bold", color="#333333")
ax.text(0.300, 0.800, "H$^+$ 만\n떼어간다", transform=ax.transAxes, ha="center",
        va="top", fontsize=11, color="#666666", linespacing=1.6)

imgA2 = draw("[S-]c1ccccc1Br", {0: f"{q('thiolate',0):+.2f}"}, {0: RICH})
put(imgA2, 0.470, 0.830, 190)
ax.text(0.470, 0.753, "티올레이트 (ArS$^-$)", transform=ax.transAxes, ha="center",
        va="top", fontsize=12, fontweight="bold", color=RICH_T)
ax.text(0.470, 0.731, "S 전하 –0.74  /  형식전하 0 → –1", transform=ax.transAxes,
        ha="center", va="top", fontsize=10.5, color="#666666")

note(0.795, 0.825,
     "여기가 '전자를 쉽게 내주는 부분'이다.\n\n"
     "S의 음전하가 –0.11 에서 –0.74 로\n약 7배 커진다. 떼어낸 것은 H$^+$ 뿐이고\n"
     "결합에 쓰이던 전자쌍은 S에 그대로 남는다.\n\n"
     "이렇게 전자가 몰린 S가 상대 분자의 탄소를\n공격해 C–S 결합을 만들고, 그 결과가\n"
     "1단계 생성물인 브로모 싸이오에터 중간체다.", RICH_T)

# ===================== B. 상대편 탄소 =====================
band_title(0.650, "B", "그런데 공격받는 탄소는 δ+ 가 아니다 - 그래서 금속이 필요하다", POOR_T)

imgB = draw("Cc1ccc(I)c(C)c1",
            {4: f"{q('aryl_iodide',4):+.2f}", 5: f"{q('aryl_iodide',5):+.2f}"},
            {4: POOR, 5: POOR})
put(imgB, 0.150, 0.545, 215)
ax.text(0.150, 0.455, "1-요오도-2,4-다이메틸벤젠", transform=ax.transAxes,
        ha="center", va="top", fontsize=12, fontweight="bold", color="#333333")
ax.text(0.150, 0.433, "C–I 탄소 –0.12  /  I –0.03", transform=ax.transAxes,
        ha="center", va="top", fontsize=10.5, color="#666666")

note(0.655, 0.540,
     "교과서 그림에서는 이 탄소에 δ+ 를 붙이지만, PM7 계산값은 –0.12 로 오히려 약한 음전하다.\n"
     "탄소(2.55)와 아이오딘(2.66)의 전기음성도가 거의 같아 전하가 한쪽으로 쏠리지 않기 때문이다.\n\n"
     "즉 티올레이트가 전하에 이끌려 그냥 들이받는 반응이 아니다.\n"
     "Cu가 먼저 C–I 결합 사이로 끼어들어(산화적 첨가) 그 탄소를 반응할 수 있게 만들어 준다.\n"
     "반응이 일어나는 진짜 이유는 전하가 아니라 C–I 결합이 약하다는 점이다.\n"
     "C–I는 C–Br보다 약해서 먼저 끊어지고, 분자의 Br은 그대로 남아 2단계의 자리가 된다.", POOR_T)

# ===================== C. 2단계 =====================
band_title(0.355, "C", "2단계도 같은 구조 - 전자를 내주는 쪽은 피페라진의 질소다", RICH_T)

imgC1 = draw("C1CNCCN1",
             {2: f"{q('piperazine',2):+.2f}", 5: f"{q('piperazine',5):+.2f}"},
             {2: RICH, 5: RICH})
put(imgC1, 0.115, 0.245, 140)
ax.text(0.115, 0.153, "피페라진", transform=ax.transAxes, ha="center", va="top",
        fontsize=12, fontweight="bold", color=RICH_T)
ax.text(0.115, 0.131, "N 전하 –0.53 (양쪽 모두)", transform=ax.transAxes,
        ha="center", va="top", fontsize=10.5, color="#666666")

imgC2 = draw("Cc1ccc(Sc2ccccc2Br)c(C)c1",
             {11: f"{q('intermediate',11):+.2f}", 12: f"{q('intermediate',12):+.2f}"},
             {11: POOR, 12: POOR})
put(imgC2, 0.395, 0.245, 250)
ax.text(0.395, 0.168, "1단계 중간체", transform=ax.transAxes, ha="center", va="top",
        fontsize=12, fontweight="bold", color="#333333")
ax.text(0.395, 0.146, "C–Br 탄소 –0.03  /  Br –0.04", transform=ax.transAxes,
        ha="center", va="top", fontsize=10.5, color="#666666")

note(0.790, 0.240,
     "질소의 고립전자쌍 때문에 N은 –0.53 으로\n전자가 풍부하다. 이쪽이 전자를 내주는 부분이다.\n\n"
     "상대인 C–Br 탄소는 –0.03 으로 역시 δ+ 가 아니다.\n"
     "그래서 2단계에서도 Pd가 C–Br 사이에 끼어들어야\n반응이 시작된다 (Buchwald–Hartwig).\n\n"
     "N이 전자를 내주며 C–N 결합이 만들어지면\n보티옥세틴이 완성된다.", RICH_T)

# ===================== 범례 / 요약 =====================
ax.text(0.5, 0.072,
        "색: 빨강 = 전자가 풍부한 원자(음전하)   |   파랑 = 전자가 부족할 것으로 흔히 표시되는 원자\n"
        "숫자: MOPAC PM7 로 계산한 원자별 부분전하 (단위: 전자 1개 = 1.0)",
        transform=ax.transAxes, ha="center", va="center", fontsize=12,
        color="#444444", linespacing=1.9,
        bbox=dict(boxstyle="round,pad=0.6", facecolor="#f5f5f5",
                  edgecolor="#cccccc", linewidth=1.2))

ax.text(0.5, 0.020,
        "정리:  전자를 내주는 쪽은 계산으로 분명하다 - 티올레이트의 S (–0.74) 와 피페라진의 N (–0.53).  "
        "받는 쪽은 전하가 만들지 않고 금속 촉매가 만든다.",
        transform=ax.transAxes, ha="center", va="center", fontsize=12.5,
        color="#8a1f1f", fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.7", facecolor="#fff6f6",
                  edgecolor=RICH_T, linewidth=1.8))

fig.text(0.5, 0.975, "전자는 어디서 나오는가 - MOPAC PM7 부분전하로 본 반응 자리",
         ha="center", fontsize=19, fontweight="bold")

fig.savefig(OUT, dpi=165, facecolor="white")
print("저장:", OUT)
