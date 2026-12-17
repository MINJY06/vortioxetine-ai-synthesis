# -*- coding: utf-8 -*-
"""보고서 그림의 공통 스타일. 강의 슬라이드(02_반응과_전자이동)에서 뽑았다.

**왜 이 모듈이 있는가**

그림을 12~15 인치로 그려 놓고 보고서에는 4.9 인치로 줄여 넣고 있었다.
그러면 11 pt 로 적은 글자가 문서에서 3~4 pt 로 찍혀 읽을 수 없다.
그림마다 크기가 제각각이면 이 실수가 반복되므로, 폭과 글자 크기를
여기 한 곳에서 정한다.

규칙
    1. 모든 그림은 FIG_W(= 본문 폭) 인치로 그린다.
    2. 문서에는 100 % 로 넣는다. 줄이지 않는다.
    3. fontsize 에 적는 숫자가 문서에 찍히는 pt 그대로다. 6 pt 아래로 내리지 않는다.

색 (슬라이드에서 추출)
    TEAL  #086d70  소제목·물질 이름·화살표
    INK   #18343b  본문 먹색
    CARD  #eff6f5  카드 배경
파스텔은 원자에 칠하는 색이고 역할을 뜻한다(슬라이드 42).
"""
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.offsetbox import AnnotationBbox, OffsetImage

from PIL import Image
from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit.Chem.Draw import rdMolDraw2D

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

FIG_W = 6.0             # 보고서 본문 폭(인치). report.docx 의 단 폭과 같다
DPI = 300
MOL_ZOOM = 72.0 / DPI   # 300 dpi 그림을 원래 크기로 놓는 배율
# 그림은 FIG_W 인치로 그리지만 문서에는 PLACED_W 인치로 들어간다. 글자도 같은 비율로
# 줄어드므로, 인쇄될 크기가 6 pt 를 넘으려면 그릴 때 그보다 크게 잡아야 한다.
PLACED_W = 5.0          # generate_report._add_figure 의 max_w 와 같아야 한다
MIN_PT = 6.0 * FIG_W / PLACED_W   # = 7.2. 이보다 작은 글자는 쓰지 않는다

TEAL = "#086d70"
INK = "#18343b"
CARD = "#eff6f5"
GREY = "#5d7276"

P_BLUE = (0.639, 0.765, 0.914)    # 전자쌍을 주는 원자
P_RED = (0.980, 0.722, 0.741)     # 받는 원자
P_YELLOW = (0.969, 0.867, 0.561)  # 이탈기
P_MINT = (0.620, 0.871, 0.843)    # 새로 생긴 결합
P_PURPLE = (0.796, 0.702, 0.890)  # 두 번째 새 결합

ROLE_LEGEND = [(P_BLUE, "주는 원자"), (P_RED, "받는 원자"),
               (P_YELLOW, "이탈기"), (P_MINT, "새 결합")]


def hexof(rgb):
    return "#%02x%02x%02x" % tuple(int(round(c * 255)) for c in rgb)


def new_figure(height_in):
    """본문 폭에 맞춘 빈 그림과 전면 축을 돌려준다."""
    fig = plt.figure(figsize=(FIG_W, height_in), dpi=DPI)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    return fig, ax


def trim(img, border=6):
    """흰 여백을 잘라 낸다."""
    bg = Image.new("RGB", img.size, (255, 255, 255))
    from PIL import ImageChops
    box = ImageChops.difference(img, bg).convert("L").point(
        lambda v: 255 if v > 8 else 0).getbbox()
    if not box:
        return img
    box = (max(0, box[0] - border), max(0, box[1] - border),
           min(img.size[0], box[2] + border), min(img.size[1], box[3] + border))
    return img.crop(box)


def render_mol(smi, highlights=None, size=(560, 430), bond_len=62,
               font_px=(34, 42), explicit_h=None):
    """분자를 300 dpi 기준으로 그린다.

    highlights: {원자번호: 파스텔색}. 양 끝이 같은 색인 결합도 함께 칠한다.
    원소 기본색은 끈다. 색은 역할만 뜻해야 하는데, 켜 두면 황이 노랑으로
    그려져 이탈기 노랑과 섞인다.
    """
    highlights = dict(highlights or {})
    mol = Chem.MolFromSmiles(smi)
    if explicit_h:
        mol = Chem.AddHs(mol, onlyOnAtoms=explicit_h)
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
    o.useBWAtomPalette()
    o.fixedBondLength = bond_len
    o.minFontSize, o.maxFontSize = font_px
    o.bondLineWidth = 4
    o.highlightRadius = 0.40
    rdMolDraw2D.PrepareAndDrawMolecule(
        d, mol, highlightAtoms=list(highlights), highlightAtomColors=highlights,
        highlightBonds=bond_ids, highlightBondColors=bond_cols)
    d.FinishDrawing()
    return trim(Image.open(io.BytesIO(d.GetDrawingText())).convert("RGB"))


def put_mol(ax, img, x, y, zoom=MOL_ZOOM):
    ax.add_artist(AnnotationBbox(OffsetImage(img, zoom=zoom), (x, y),
                                 xycoords="axes fraction", frameon=False, pad=0.0))


def mol_width(img, zoom=MOL_ZOOM):
    """그림을 놓았을 때 차지하는 폭(축 비율)."""
    return img.size[0] * zoom / (FIG_W * 72.0)


def card(ax, x, y, w, h, radius=0.012, color=CARD):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, transform=ax.transAxes,
        boxstyle="round,pad=0,rounding_size=%g" % radius,
        facecolor=color, edgecolor="none", zorder=0))


def title(ax, text, sub=None, y=0.962, x=0.035, size=11.5):
    ax.text(x, y, text, ha="left", va="center", fontsize=size,
            fontweight="bold", color=INK, transform=ax.transAxes)
    if sub:
        ax.text(x, y - 0.047 * (0.5 / 0.5), sub, ha="left", va="center",
                fontsize=7.2, color=GREY, transform=ax.transAxes)


def color_legend(ax, items, y=0.030, x0=0.035, size=6.2):
    """색이 무엇을 뜻하는지 한 줄로. 한글은 글자당 폭이 넓다."""
    cx = x0
    for col, text in items:
        ax.add_patch(plt.Circle((cx + 0.008, y), 0.0078, transform=ax.transAxes,
                                facecolor=hexof(col), edgecolor="none"))
        ax.text(cx + 0.021, y, text, ha="left", va="center", fontsize=size,
                color=GREY, transform=ax.transAxes)
        cx += 0.021 + 0.0125 * len(text) + 0.016


def save(fig, out, quiet=False):
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=DPI, facecolor="white")
    plt.close(fig)
    im = Image.open(out)
    if not quiet:
        print("저장: %s  (%.2f x %.2f in, 문서에 100 %% 로)"
              % (out.name, im.size[0] / DPI, im.size[1] / DPI))
    return im.size
