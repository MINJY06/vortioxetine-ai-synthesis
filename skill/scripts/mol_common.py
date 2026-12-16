# -*- coding: utf-8 -*-
"""분자 구조 그림을 matplotlib 위에 배치하는 공용 유틸.

핵심: place_mol()은 그린 상자의 실제 크기를 축 좌표계 비율로 돌려준다.
     캡션/화살표를 이 값 기준으로 놓아야 글자가 구조 위에 겹치지 않는다.

Malgun Gothic 글리프 제약: U+27F6, U+2933, U+2212, U+21D3, U+207A, U+207B 사용 금지.
대신 U+2192(->), U+2013(-), mathtext $^+$ / $^-$ 를 쓴다.
"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager, rcParams
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
from PIL import Image, ImageChops
from rdkit import Chem
from rdkit.Chem import Draw, AllChem

sys.stdout.reconfigure(encoding="utf-8")
for _f in ("Malgun Gothic", "NanumGothic", "Gulim"):
    if any(_f == x.name for x in font_manager.fontManager.ttflist):
        rcParams["font.family"] = _f
        break
rcParams["axes.unicode_minus"] = False

TARGET = "#1565c0"     # 목표 물질
INTER = "#6a1b9a"      # 중간체
STOCK = "#2e7d32"      # 상용 원료
WARN = "#c62828"       # 경고 / 적용범위 밖
ACCENT = "#b26500"
GREY = "#555555"


def full_axes(fig):
    """그림 전체를 차지하는 좌표계. 비율 계산을 단순하게 만든다."""
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    return ax


def trim_white(img, border=8):
    im = img.convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    bbox = ImageChops.difference(im, bg).getbbox()
    if bbox:
        im = im.crop((max(0, bbox[0] - border), max(0, bbox[1] - border),
                      min(im.size[0], bbox[2] + border), min(im.size[1], bbox[3] + border)))
    return im


def mol_png(smi, size=(600, 460)):
    mol = Chem.MolFromSmiles(smi)
    if mol is None:
        raise ValueError("SMILES 파싱 실패: " + smi)
    AllChem.Compute2DCoords(mol)
    return trim_white(Draw.MolToImage(mol, size=size))


def place_mol(ax, smi, x, y, width_pt=200.0, color=GREY, lw=2.2, render=(600, 460)):
    """(x, y)에 분자를 폭 width_pt(포인트)로 놓는다. 반환: (반폭, 반높이) 축 비율.

    테두리는 그리지 않는다. 물질의 종류(목표/중간체/원료)는 이름표 글자 색으로만
    구분한다. color 인자는 호출부에서 이름표 색을 맞추는 용도로만 남겨 둔다.
    """
    img = mol_png(smi, size=render)
    zoom = width_pt / img.size[0]
    ax.add_artist(AnnotationBbox(
        OffsetImage(img, zoom=zoom), (x, y),
        xycoords="axes fraction", frameon=False, pad=0.0,
    ))
    fig = ax.figure
    ax_w = ax.get_position().width * fig.get_figwidth() * 72.0
    ax_h = ax.get_position().height * fig.get_figheight() * 72.0
    margin = 3.0
    hw = (width_pt / 2.0 + margin) / ax_w
    hh = (img.size[1] * zoom / 2.0 + margin) / ax_h
    return hw, hh


def caption(ax, x, y_top, name, sub=None, color=GREY, fs=12.0, subfs=10.0, gap=0.013):
    """y_top(상자 아래쪽 경계) 바로 밑에 이름과 부제를 쓴다."""
    ax.text(x, y_top - gap, name, transform=ax.transAxes, ha="center", va="top",
            fontsize=fs, fontweight="bold", color=color)
    if sub:
        fig_h = ax.get_position().height * ax.figure.get_figheight() * 72.0
        ax.text(x, y_top - gap - (fs * 1.55) / fig_h, sub, transform=ax.transAxes,
                ha="center", va="top", fontsize=subfs, color="#6b6b6b")
