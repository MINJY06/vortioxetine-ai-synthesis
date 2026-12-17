# -*- coding: utf-8 -*-
"""단계별 반응 패널. 강의 슬라이드(02_반응과_전자이동) 68쪽 구성을 그대로 따른다.

구성
    제목 / 부제
    구조식 한 줄      반응물 + 반응물 -> 생성물, 화살표 위아래에 조건
    이름              물질 이름(청록 굵게) 과 작용기(회색)
    카드 3개          (1) (2) (3) 를 가로로 나란히. 세로 목록이 아니다.
    아래 넓은 카드     핵심 / 계산 / 역할

색은 작용기 종류가 아니라 **반응에서의 역할**을 뜻한다(슬라이드 42).
    파랑 = 전자쌍을 주는 원자    빨강 = 받는 원자
    노랑 = 이탈기               민트 = 새로 생긴 결합
    보라 = 두 번째 새 결합
원자에 칠하는 색은 슬라이드처럼 옅은 파스텔이다. 진한 원색은 구조를 가린다.

크기 규칙 (중요)
    보고서 본문 폭이 6.0 인치다. 그림을 12 인치로 그려서 4.9 인치로 줄여 넣으면
    11 pt 글자가 4.3 pt 로 찍혀 읽을 수 없다. 그래서 처음부터 본문 폭에 맞춰
    그리고, 글자 크기는 문서에 찍힐 크기 그대로 적는다.

출력: report/figures/fig_step1_panel.png, report/figures/fig_step2_panel.png
"""
import io
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from matplotlib.patches import FancyBboxPatch

from PIL import Image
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
FIGDIR = ROOT / "report" / "figures"

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

# ── 슬라이드에서 그대로 뽑은 색 ────────────────────────────────────
TEAL = "#086d70"       # 소제목·물질 이름·화살표
INK = "#18343b"        # 본문 먹색
CARD = "#eff6f5"       # 카드 배경
GREY = "#5d7276"

# 원자에 칠하는 파스텔 (RDKit 은 0~1 실수 튜플을 받는다)
P_BLUE = (0.639, 0.765, 0.914)    # #a3c3e9  주는 원자
P_RED = (0.980, 0.722, 0.741)     # #fab8bd  받는 원자
P_YELLOW = (0.969, 0.867, 0.561)  # #f7dd8f  이탈기
P_MINT = (0.620, 0.871, 0.843)    # #9eded7  새 결합
P_PURPLE = (0.796, 0.702, 0.890)  # #cbb3e3  두 번째 새 결합

FIG_W = 6.0             # 보고서 본문 폭. 문서에는 100 % 로 넣는다
DPI = 300
MOL_ZOOM = 72.0 / DPI   # 300 dpi 로 그린 그림을 원래 크기로 놓는다


def hexof(rgb):
    return "#%02x%02x%02x" % tuple(int(round(c * 255)) for c in rgb)


def render(smi, highlights, size=(560, 430)):
    """highlights: {원자번호: 파스텔색}. 양 끝이 같은 색인 결합도 함께 칠한다."""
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
    o.useBWAtomPalette()        # 색은 역할만 뜻한다. 원소 기본색을 끈다
    o.fixedBondLength = 62      # 분자마다 축척이 달라지지 않게 고정
    o.minFontSize = 34          # 300 dpi 기준. 34 px 는 8.2 pt 로 찍힌다
    o.maxFontSize = 42
    o.bondLineWidth = 4
    o.highlightRadius = 0.40
    rdMolDraw2D.PrepareAndDrawMolecule(
        d, mol,
        highlightAtoms=list(highlights), highlightAtomColors=highlights,
        highlightBonds=bond_ids, highlightBondColors=bond_cols)
    d.FinishDrawing()
    return trim_white(Image.open(io.BytesIO(d.GetDrawingText())).convert("RGB"))


def card(ax, x, y, w, h, radius=0.012):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, transform=ax.transAxes,
        boxstyle="round,pad=0,rounding_size=%g" % radius,
        facecolor=CARD, edgecolor="none", zorder=0))


def panel(spec, out, fig_h):
    fig = plt.figure(figsize=(FIG_W, fig_h), dpi=DPI)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    fig_w_pt = FIG_W * 72.0

    # ── 제목 ─────────────────────────────────────────────────
    ax.text(0.035, 0.962, spec["title"], ha="left", va="center",
            fontsize=11.5, fontweight="bold", color=INK, transform=ax.transAxes)
    ax.text(0.035, 0.915, spec["subtitle"], ha="left", va="center",
            fontsize=7.2, color=GREY, transform=ax.transAxes)

    # ── 구조식 한 줄 ──────────────────────────────────────────
    # 분자마다 폭이 달라 고정 좌표에 놓으면 겹친다. 실제 폭을 재서 차례로 놓는다.
    ymol = 0.735
    imgs = [render(*spec[k][:2]) for k in ("left", "right", "product")]
    widths = [im.size[0] * MOL_ZOOM / fig_w_pt for im in imgs]
    plus_w, arrow_w, pad = 0.030, 0.175, 0.016
    total = sum(widths) + plus_w + arrow_w + pad * 4
    x = max(0.02, (1.0 - total) / 2.0)
    centers = []
    for i, (im, w) in enumerate(zip(imgs, widths)):
        ax.add_artist(AnnotationBbox(OffsetImage(im, zoom=MOL_ZOOM),
                                     (x + w / 2.0, ymol), xycoords="axes fraction",
                                     frameon=False, pad=0.0))
        centers.append(x + w / 2.0)
        x += w + pad
        if i == 0:
            ax.text(x + plus_w / 2.0, ymol, "+", ha="center", va="center",
                    fontsize=12, color=INK, transform=ax.transAxes)
            x += plus_w + pad
        elif i == 1:
            ax.annotate("", xy=(x + arrow_w - 0.004, ymol), xytext=(x + 0.004, ymol),
                        xycoords="axes fraction",
                        arrowprops=dict(arrowstyle="-|>", lw=1.6, color=TEAL,
                                        shrinkA=0, shrinkB=0, mutation_scale=11))
            ax.text(x + arrow_w / 2.0, ymol + 0.028, spec["cond_top"],
                    ha="center", va="bottom", fontsize=7.2, color=INK,
                    transform=ax.transAxes)
            ax.text(x + arrow_w / 2.0, ymol - 0.030, spec["cond_bottom"],
                    ha="center", va="top", fontsize=7.2, color=GREY,
                    linespacing=1.45, transform=ax.transAxes)
            x += arrow_w + pad

    # ── 이름 (청록 굵게) 과 작용기 (회색) ────────────────────────
    yname = 0.572
    for c, key in zip(centers, ("left", "right", "product")):
        ax.text(c, yname, spec[key][2], ha="center", va="top", fontsize=8,
                fontweight="bold", color=TEAL, transform=ax.transAxes)
        ax.text(c, yname - 0.038, spec[key][3], ha="center", va="top",
                fontsize=7.2, color=GREY, linespacing=1.4, transform=ax.transAxes)

    # ── 번호 카드 3개를 가로로 ──────────────────────────────────
    ytop, ch = 0.455, 0.185
    gap, side = 0.016, 0.035
    cw = (1.0 - side * 2 - gap * 2) / 3.0
    for i, (head, body) in enumerate(spec["mechanism"]):
        cx = side + i * (cw + gap)
        card(ax, cx, ytop - ch, cw, ch)
        ax.text(cx + 0.014, ytop - 0.038,
                "①②③"[i] + " " + head, ha="left", va="center",
                fontsize=7.2, fontweight="bold", color=TEAL, transform=ax.transAxes)
        ax.text(cx + 0.014, ytop - 0.068, body, ha="left", va="top",
                fontsize=7.2, color=INK, linespacing=1.55, transform=ax.transAxes)

    # ── 아래 넓은 카드: 핵심 / 계산 / 역할 ───────────────────────
    btop, bh = 0.258, 0.176
    card(ax, side, btop - bh, 1.0 - side * 2, bh)
    y = btop - 0.038
    for tag, text in spec["notes"]:
        ax.text(side + 0.018, y, tag, ha="left", va="center", fontsize=7.2,
                fontweight="bold", color=TEAL, transform=ax.transAxes)
        ax.text(side + 0.082, y, text, ha="left", va="center", fontsize=7.2,
                color=INK, transform=ax.transAxes)
        y -= 0.052

    # ── 색 범례 (맨 아래 한 줄) ─────────────────────────────────
    cx = side
    for col, text in spec["colorkey"]:
        ax.add_patch(plt.Circle((cx + 0.008, 0.030), 0.0078, transform=ax.transAxes,
                                facecolor=hexof(col), edgecolor="none"))
        ax.text(cx + 0.021, 0.030, text, ha="left", va="center", fontsize=7.2,
                color=GREY, transform=ax.transAxes)
        # 한글 한 글자가 6.2 pt 에서 약 0.013 축비율을 쓴다
        cx += 0.021 + 0.0125 * len(text) + 0.016

    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=DPI, facecolor="white")
    plt.close(fig)
    im = Image.open(out)
    print("저장: %s  (%.2f x %.2f in, 문서에 100 %% 로 들어간다)"
          % (out.relative_to(ROOT), im.size[0] / DPI, im.size[1] / DPI))


STEP1 = {
    "title": "1단계 · C–S 결합 형성",
    "subtitle": "금속이 C–I 결합에 먼저 끼어든 뒤 황이 그 탄소와 이어진다 (Cu 촉매 티오에터화)",
    "left": ("Sc1ccccc1Br", {0: P_BLUE, 7: P_YELLOW},
             "2–브로모티오페놀", "티올 · 주는 쪽"),
    "right": ("Cc1ccc(I)c(C)c1", {4: P_RED, 5: P_YELLOW},
              "2,4–다이메틸아이오도벤젠", "아릴 아이오다이드 · 받는 쪽"),
    "product": ("Cc1ccc(Sc2ccccc2Br)c(C)c1", {4: P_MINT, 5: P_MINT, 12: P_YELLOW},
                "티오에터 중간체", "새 C–S 결합"),
    "cond_top": "Cu(I) · KOH",
    "cond_bottom": "170 ℃ (ASKCOS 1위)\nDMF (Parrot 1위)",
    "colorkey": [(P_BLUE, "주는 원자 S"), (P_RED, "받는 탄소"),
                 (P_YELLOW, "이탈기 I"), (P_MINT, "새 C–S 결합")],
    "mechanism": [
        ("산–염기", "KOH 가 S–H 의 H 를\n떼어 티올레이트를\n만든다"),
        ("S 가 Cu 에 붙음", "티올레이트가 구리에\n배위해 Cu–S 를\n만든다"),
        ("C–S 결합 생성", "아이오딘이 떠나고\n새 C–S 결합이 생긴다.\nCu 는 돌아온다"),
    ],
    "notes": [
        ("핵심", "황이 전자쌍을 주고 아이오딘이 떠난다. 아이오딘은 좋은 이탈기다."),
        ("계산", "티올레이트 HOMO 의 73 % 가 황에 있다. 다만 C–I 탄소는 PM7 전하 –0.12 로 δ+ 가 아니다."),
        ("역할", "Cu = 촉매, KOH = S–H 의 H 제거, DMF = 비양성자성 극성 용매."),
    ],
}

STEP2 = {
    "title": "2단계 · C–N 결합 형성 (Buchwald–Hartwig)",
    "subtitle": "피페라진의 질소가 아릴 브로마이드에 붙는다. sp$^2$ 탄소라 Pd 가 중개한다",
    "left": ("Cc1ccc(Sc2ccccc2Br)c(C)c1", {11: P_RED, 12: P_YELLOW},
             "티오에터 중간체", "아릴 브로마이드 · 받는 쪽"),
    "right": ("C1CNCCN1", {2: P_BLUE, 5: P_BLUE},
              "피페라진", "2차 아민 · 주는 쪽"),
    "product": ("Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1", {11: P_PURPLE, 12: P_PURPLE, 15: P_BLUE},
                "보티옥세틴", "두 번째 새 결합 C–N"),
    "cond_top": "Pd(dba)$_2$ · 비스포스핀",
    "cond_bottom": "NaOtBu, 톨루엔, 101.5 ℃\n(ASKCOS 1위)",
    "colorkey": [(P_BLUE, "주는 원자 N"), (P_RED, "받는 탄소"),
                 (P_YELLOW, "이탈기 Br"), (P_PURPLE, "두 번째 새 결합")],
    "mechanism": [
        ("oxidative addition", "Pd(0) 가 C–Br 사이에\n끼어든다\n→ Ar–Pd–Br"),
        ("amine coordination", "피페라진 N 이 Pd 에 붙고\nNaOtBu 가 N–H 의\nH 를 뗀다"),
        ("reductive elimination", "Ar–N 결합이 생기며\nPd(0) 가 돌아온다\n(촉매)"),
    ],
    "notes": [
        ("핵심", "sp$^2$ 탄소는 SN2 가 되지 않는다. 그래서 Pd 가 탄소와 N 을 중개한다."),
        ("계산", "피페라진 HOMO 는 두 질소에 32 % 씩 나뉘어, 어느 쪽이 붙어도 같은 물질이 된다."),
        ("주의", "남은 N–H 에 한 번 더 붙을 수 있다. 한 번만 붙는 것은 조건이 정한다."),
    ],
}

if __name__ == "__main__":
    panel(STEP1, FIGDIR / "fig_step1_panel.png", fig_h=4.30)
    panel(STEP2, FIGDIR / "fig_step2_panel.png", fig_h=4.30)
