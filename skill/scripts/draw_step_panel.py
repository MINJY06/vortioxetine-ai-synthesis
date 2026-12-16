# -*- coding: utf-8 -*-
"""단계별 반응 패널. 한 단계에 그림 하나, 그 아래 설명.

강의 슬라이드(02_반응과_전자이동)의 구성을 따른다.
  - 슬라이드 42 '색 구분': 색은 작용기 종류가 아니라 **반응에서의 역할**을 뜻한다.
        파랑 = 전자쌍을 주는 원자      빨강 = 전자쌍을 받는 원자
        노랑 = 이탈기·끊기는 결합      청록 = 새로 생긴 결합
        보라 = 두 번째 새 결합
  - 슬라이드 68 'sp2 탄소의 C-N 결합 형성': 구조식 한 줄 → 번호 단계 → 핵심/설명/역할.
  - 구조 옆에는 물질 이름과 작용기만 적는다. 해설은 구조 밖, 아래쪽에 모은다.

출력: figures/fig_step1_panel.png, figures/fig_step2_panel.png
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.offsetbox import AnnotationBbox, OffsetImage

from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit.Chem.Draw import rdMolDraw2D

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mol_common import trim_white  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parents[2]
FIGDIR = ROOT / "figures"

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

# 슬라이드 42 의 색 규칙
BLUE = (0.082, 0.396, 0.753)    # 전자쌍을 주는 원자
RED = (0.776, 0.157, 0.157)     # 전자쌍을 받는 원자
YELLOW = (0.953, 0.761, 0.141)  # 이탈기
TEAL = (0.000, 0.600, 0.580)    # 새로 생긴 결합
PURPLE = (0.416, 0.106, 0.604)  # 두 번째 새 결합
INK = "#1a1a1a"
GREY = "#5a5a5a"


def hexof(rgb):
    return "#%02x%02x%02x" % tuple(int(round(c * 255)) for c in rgb)


def render(smi, highlights, size=(620, 470)):
    """highlights: {원자번호: 색}. 결합도 양 끝이 같은 색이면 함께 칠한다."""
    mol = Chem.MolFromSmiles(smi)
    AllChem.Compute2DCoords(mol)
    bond_ids, bond_cols = [], {}
    for b in mol.GetBonds():
        a, z = b.GetBeginAtomIdx(), b.GetEndAtomIdx()
        if a in highlights and z in highlights and highlights[a] == highlights[z]:
            bond_ids.append(b.GetIdx())
            bond_cols[b.GetIdx()] = highlights[a]
    d = rdMolDraw2D.MolDraw2DCairo(*size)
    o = d.drawOptions()
    o.addStereoAnnotation = False
    o.highlightRadius = 0.34
    o.bondLineWidth = 2
    # 분자마다 크기가 달라 보이지 않도록 결합 길이를 고정한다
    o.useBWAtomPalette()   # 원소 기본색을 끈다. 색은 역할만 뜻한다(슬라이드 42)
    o.fixedBondLength = 42
    o.minFontSize = 15
    o.maxFontSize = 22
    rdMolDraw2D.PrepareAndDrawMolecule(
        d, mol,
        highlightAtoms=list(highlights), highlightAtomColors=highlights,
        highlightBonds=bond_ids, highlightBondColors=bond_cols)
    d.FinishDrawing()
    import io
    from PIL import Image
    return trim_white(Image.open(io.BytesIO(d.GetDrawingText())).convert("RGB"))


MOL_ZOOM = 0.60   # 모든 분자에 같은 배율을 써야 크기 비교가 된다


def put(ax, img, x, y, zoom=MOL_ZOOM):
    """축 좌표 (x, y) 중심에 그림을 놓는다. 배율은 모든 분자가 같다."""
    ax.add_artist(AnnotationBbox(OffsetImage(img, zoom=zoom), (x, y),
                                 xycoords="axes fraction", frameon=False, pad=0.0))


def name_under(ax, x, y, name, sub):
    ax.text(x, y, name, transform=ax.transAxes, ha="center", va="top",
            fontsize=12.5, fontweight="bold", color=INK)
    ax.text(x, y - 0.052, sub, transform=ax.transAxes, ha="center", va="top",
            fontsize=10.5, color=GREY)


def panel(spec, out):
    fig = plt.figure(figsize=(12.6, 8.6), dpi=170)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")

    # 제목
    ax.text(0.5, 0.965, spec["title"], ha="center", va="center",
            fontsize=21, fontweight="bold", color=INK, transform=ax.transAxes)
    ax.text(0.5, 0.922, spec["subtitle"], ha="center", va="center",
            fontsize=12.5, color=GREY, transform=ax.transAxes)

    # ── 구조식 한 줄 ──────────────────────────────────────
    # 분자마다 폭이 달라 고정 좌표에 놓으면 겹친다. 실제 폭을 재서 차례로 놓는다.
    ymol = 0.742
    fig_w_pt = fig.get_figwidth() * 72.0
    imgs = [render(*spec[k][:2]) for k in ("left", "right", "product")]
    widths = [im.size[0] * MOL_ZOOM / fig_w_pt for im in imgs]   # 축 비율
    plus_w, arrow_w, pad = 0.040, 0.135, 0.022
    total = widths[0] + plus_w + widths[1] + arrow_w + widths[2] + pad * 4
    x = (1.0 - total) / 2.0 + pad
    centers = []
    for i, (im, w) in enumerate(zip(imgs, widths)):
        put(ax, im, x + w / 2.0, ymol)
        centers.append(x + w / 2.0)
        x += w + pad
        if i == 0:
            ax.text(x + plus_w / 2.0, ymol, "+", ha="center", va="center",
                    fontsize=24, color=INK, transform=ax.transAxes)
            x += plus_w + pad
        elif i == 1:
            ax.annotate("", xy=(x + arrow_w - 0.012, ymol), xytext=(x + 0.012, ymol),
                        xycoords="axes fraction",
                        arrowprops=dict(arrowstyle="-|>", lw=2.6, color=INK,
                                        shrinkA=0, shrinkB=0, mutation_scale=22))
            ax.text(x + arrow_w / 2.0, ymol + 0.030, spec["cond_top"],
                    ha="center", va="bottom", fontsize=11, fontweight="bold",
                    color=INK, transform=ax.transAxes)
            ax.text(x + arrow_w / 2.0, ymol - 0.032, spec["cond_bottom"],
                    ha="center", va="top", fontsize=10, color=GREY,
                    transform=ax.transAxes)
            x += arrow_w + pad

    yname = 0.572
    for c, key in zip(centers, ("left", "right", "product")):
        name_under(ax, c, yname, *spec[key][2:])

    # ── 색이 뜻하는 것 ────────────────────────────────────
    ybar = 0.452
    ax.add_patch(plt.Rectangle((0.045, ybar - 0.028), 0.91, 0.056,
                               transform=ax.transAxes, facecolor="#f5f7f9",
                               edgecolor="#dde3e8", lw=1.0, zorder=0))
    cx = 0.075
    for col, text in spec["colorkey"]:
        ax.add_patch(plt.Circle((cx, ybar), 0.0105, transform=ax.transAxes,
                                facecolor=hexof(col), edgecolor="none", zorder=2))
        ax.text(cx + 0.019, ybar, text, ha="left", va="center", fontsize=11,
                color=INK, transform=ax.transAxes)
        cx += 0.019 + 0.0062 * len(text) + 0.035

    # ── 번호 단계 ─────────────────────────────────────────
    y = 0.372
    for i, (head, body) in enumerate(spec["mechanism"], 1):
        ax.text(0.055, y, "①②③④"[i - 1], ha="left", va="center",
                fontsize=15, fontweight="bold", color=hexof(BLUE), transform=ax.transAxes)
        ax.text(0.092, y, head, ha="left", va="center", fontsize=12.5,
                fontweight="bold", color=INK, transform=ax.transAxes)
        ax.text(0.345, y, body, ha="left", va="center", fontsize=11.5,
                color="#333", transform=ax.transAxes)
        y -= 0.058

    # ── 핵심 / 설명 / 역할 ────────────────────────────────
    y -= 0.012
    ax.plot([0.045, 0.955], [y, y], transform=ax.transAxes, color="#dde3e8", lw=1.2)
    y -= 0.050
    for tag, text in spec["notes"]:
        ax.text(0.055, y, tag, ha="left", va="center", fontsize=12,
                fontweight="bold", color=hexof(TEAL), transform=ax.transAxes)
        ax.text(0.125, y, text, ha="left", va="center", fontsize=11.5,
                color=INK, transform=ax.transAxes)
        y -= 0.054

    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=170, facecolor="white")
    plt.close(fig)
    print("저장:", out.relative_to(ROOT))


STEP1 = {
    "title": "1단계 · C–S 결합 만들기",
    "subtitle": "2–브로모티오페놀의 황이 아이오도벤젠의 탄소를 공격한다 (Cu 촉매 티오에터화)",
    # (SMILES, {원자번호: 색}, 이름, 부제)
    "left": ("Sc1ccccc1Br", {0: BLUE, 7: YELLOW},
             "2–브로모티오페놀", "티올 · 전자쌍을 주는 쪽"),
    "right": ("Cc1ccc(I)c(C)c1", {4: RED, 5: YELLOW},
              "2,4–다이메틸아이오도벤젠", "아릴 아이오다이드 · 받는 쪽"),
    "product": ("Cc1ccc(Sc2ccccc2Br)c(C)c1", {4: TEAL, 5: TEAL, 12: YELLOW},
                "티오에터 중간체", "새 C–S 결합"),
    "cond_top": "Cu(I) · KOH",
    "cond_bottom": "DMF, 170 ℃\n(ASKCOS 1위)",
    "colorkey": [(BLUE, "주는 원자 S"), (RED, "받는 탄소 C–I"),
                 (YELLOW, "이탈기 I, 남는 Br"), (TEAL, "새 C–S 결합")],
    "mechanism": [
        ("산–염기", "KOH가 S–H의 H를 떼어 ArS$^-$(티올레이트)를 만든다"),
        ("S가 Cu에 붙음", "티올레이트가 구리에 배위해 Cu–S를 만든다"),
        ("C–S 결합 생성", "아이오딘이 떨어져 나가고 새 C–S 결합이 생긴다. Cu는 돌아온다"),
    ],
    "notes": [
        ("핵심", "황이 전자쌍을 주고 아이오딘이 떠난다. 아이오딘은 좋은 이탈기다."),
        ("계산", "티올레이트 HOMO의 73 %가 황에 있고, 아이오도벤젠 LUMO의 28 %가 C–I 탄소에 있다."),
        ("역할", "Cu = 촉매, KOH = S–H의 H 제거, DMF = 비양성자성 극성 용매."),
    ],
}

STEP2 = {
    "title": "2단계 · C–N 결합 만들기 (Buchwald–Hartwig)",
    "subtitle": "피페라진의 질소가 아릴 브로마이드의 탄소에 붙는다. sp$^2$ 탄소라 Pd가 중개한다",
    "left": ("Cc1ccc(Sc2ccccc2Br)c(C)c1", {11: RED, 12: YELLOW},
             "티오에터 중간체", "아릴 브로마이드 · 받는 쪽"),
    "right": ("C1CNCCN1", {2: BLUE, 5: BLUE},
              "피페라진", "2차 아민 · 주는 쪽 (N 두 개)"),
    "product": ("Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1", {11: PURPLE, 12: PURPLE, 15: BLUE},
                "보티옥세틴", "두 번째 새 결합 C–N"),
    "cond_top": "Pd(dba)₂ · 비스포스핀",
    "cond_bottom": "NaOtBu, 톨루엔, 101.5 ℃\n(ASKCOS 1위)",
    "colorkey": [(BLUE, "주는 원자 N"), (RED, "받는 탄소 C–Br"),
                 (YELLOW, "이탈기 Br"), (PURPLE, "두 번째 새 결합 C–N")],
    "mechanism": [
        ("oxidative addition", "Pd(0)가 C–Br 사이에 끼어든다 → Ar–Pd–Br"),
        ("amine coordination", "피페라진 N이 Pd에 붙고, NaOtBu가 N–H의 H를 뗀다"),
        ("reductive elimination", "Ar–N 결합이 생기며 Pd(0)가 돌아온다 (촉매)"),
    ],
    "notes": [
        ("핵심", "sp$^2$ 탄소는 SN2가 되지 않는다. 그래서 Pd가 탄소와 N을 중개한다."),
        ("계산", "피페라진 HOMO는 두 질소에 32 %씩 똑같이 나뉘어 있어 어느 쪽이 붙어도 같은 물질이 된다."),
        ("주의", "남은 N–H에 한 번 더 붙을 수 있다. 한 번만 붙는 것은 조건이 정한다."),
    ],
}

if __name__ == "__main__":
    panel(STEP1, FIGDIR / "fig_step1_panel.png")
    panel(STEP2, FIGDIR / "fig_step2_panel.png")
