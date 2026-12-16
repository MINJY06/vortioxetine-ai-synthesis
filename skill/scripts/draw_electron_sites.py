# -*- coding: utf-8 -*-
"""어느 원자가 전자를 내주고 어느 원자가 받는가 - MOPAC PM7 부분전하로 표시.

숫자는 전부 results/charges_20261216/mopac_charges.json 에서 읽어온 계산값이다.

구성은 강의 슬라이드를 따른다. 구조는 위, 설명은 그 아래 카드.
구조 옆에 글상자를 두지 않는다.

크기는 slide_style.FIG_W(보고서 본문 폭)에 맞춘다. 예전에는 15 인치로 그려
4.9 인치로 줄여 넣는 바람에 12 pt 글자가 3 pt 로 찍혀 읽을 수 없었다.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import slide_style as S  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "figures" / "fig_electron_sites.png"
Q = json.loads((ROOT / "results" / "charges_20261216" / "mopac_charges.json")
               .read_text(encoding="utf-8"))


def q(key, idx):
    return Q[key]["charges"][idx]["charge"]


def band(ax, letter, head, y_title, mols, y_mol, y_name, note):
    """한 묶음: 글머리 -> 구조 한 줄 -> 이름/전하 -> 설명 카드."""
    ax.text(0.035, y_title, letter, ha="left", va="center", fontsize=8,
            fontweight="bold", color=S.TEAL, transform=ax.transAxes)
    ax.text(0.068, y_title, head, ha="left", va="center", fontsize=8,
            fontweight="bold", color=S.INK, transform=ax.transAxes)

    imgs = [S.render_mol(m["smi"], m["hl"], size=(520, 400), bond_len=54,
                         font_px=(30, 38), explicit_h=m.get("addH"))
            for m in mols]
    widths = [S.mol_width(im) for im in imgs]
    arrows = sum(1 for m in mols if m.get("arrow_after"))
    aw, pad = 0.150, 0.022
    total = sum(widths) + arrows * aw + pad * (len(mols) - 1 + arrows)
    x = max(0.03, (1.0 - total) / 2.0)
    for im, w, m in zip(imgs, widths, mols):
        S.put_mol(ax, im, x + w / 2.0, y_mol)
        cx = x + w / 2.0
        ax.text(cx, y_name, m["name"], ha="center", va="top", fontsize=7.4,
                fontweight="bold", color=S.TEAL, transform=ax.transAxes)
        ax.text(cx, y_name - 0.026, m["charge"], ha="center", va="top",
                fontsize=6.6, color=S.GREY, transform=ax.transAxes)
        x += w + pad
        if m.get("arrow_after"):
            ax.annotate("", xy=(x + aw - 0.004, y_mol), xytext=(x + 0.004, y_mol),
                        xycoords="axes fraction",
                        arrowprops=dict(arrowstyle="-|>", lw=1.5, color=S.TEAL,
                                        shrinkA=0, shrinkB=0, mutation_scale=10))
            ax.text(x + aw / 2.0, y_mol + 0.020, m["arrow_after"], ha="center",
                    va="bottom", fontsize=6.6, color=S.INK, transform=ax.transAxes)
            x += aw + pad

    top = y_name - 0.048          # 전하 줄 아래로 충분히 내린다
    S.card(ax, 0.035, top - 0.058, 0.930, 0.058)
    ax.text(0.052, top - 0.029, note, ha="left", va="center", fontsize=6.5,
            color=S.INK, linespacing=1.70, transform=ax.transAxes)


def main():
    fig, ax = S.new_figure(6.85)
    ax.text(0.035, 0.975, "전자는 어디서 나오는가", ha="left", va="center",
            fontsize=11.5, fontweight="bold", color=S.INK, transform=ax.transAxes)
    ax.text(0.035, 0.944, "MOPAC PM7 로 계산한 원자별 부분전하 (전자 1개 = 1.0)",
            ha="left", va="center", fontsize=7.2, color=S.GREY, transform=ax.transAxes)

    # A. 티올 -> 티올레이트
    band(ax, "A", "염기가 S–H 의 수소를 떼면 S 가 전자를 내줄 수 있게 된다",
         0.902,
         [{"smi": "Sc1ccccc1Br", "hl": {0: S.P_RED, 8: S.P_BLUE}, "addH": [0],
           "name": "2–브로모티오페놀", "charge": "S %+.2f  /  H %+.2f"
           % (q("thiophenol", 0), q("thiophenol", 8)), "arrow_after": "KOH"},
          {"smi": "[S-]c1ccccc1Br", "hl": {0: S.P_RED},
           "name": "티올레이트 (ArS$^-$)",
           "charge": "S %+.2f  /  형식전하 0 → –1" % q("thiolate", 0)}],
         y_mol=0.812, y_name=0.726,
         note="떼어낸 것은 H$^+$ 뿐인데 S 의 음전하는 약 7배 커진다. 결합에 쓰이던 전자쌍이 S 에 그대로 남기 때문이다.\n"
              "전자가 몰린 이 S 가 상대 분자의 탄소를 공격해 1단계의 C–S 결합을 만든다.")

    # B. 공격받는 탄소
    band(ax, "B", "그런데 공격받는 탄소는 δ+ 가 아니다 — 그래서 금속이 필요하다",
         0.592,
         [{"smi": "Cc1ccc(I)c(C)c1", "hl": {4: S.P_BLUE, 5: S.P_BLUE},
           "name": "1–요오도–2,4–다이메틸벤젠",
           "charge": "C–I 탄소 %+.2f  /  I %+.2f"
           % (q("aryl_iodide", 4), q("aryl_iodide", 5))}],
         y_mol=0.512, y_name=0.432,
         note="교과서는 이 탄소에 δ+ 를 붙이지만 PM7 계산값은 오히려 약한 음전하다.\n"
              "탄소(2.55)와 아이오딘(2.66)의 전기음성도가 거의 같기 때문이다. "
              "Cu 가 먼저 C–I 사이에 끼어들어야 한다. C–I 가 C–Br 보다 약해 먼저 끊어지고, Br 은 남아 2단계의 자리가 된다.")

    # C. 2단계
    band(ax, "C", "2단계도 같은 구조 — 전자를 내주는 쪽은 피페라진의 질소다",
         0.300,
         [{"smi": "C1CNCCN1", "hl": {2: S.P_RED, 5: S.P_RED}, "name": "피페라진",
           "charge": "N %+.2f (양쪽 모두)" % q("piperazine", 2)},
          {"smi": "Cc1ccc(Sc2ccccc2Br)c(C)c1", "hl": {11: S.P_BLUE, 12: S.P_BLUE},
           "name": "1단계 중간체", "charge": "C–Br 탄소 %+.2f  /  Br %+.2f"
           % (q("intermediate", 11), q("intermediate", 12))}],
         y_mol=0.218, y_name=0.136,
         note="질소의 고립전자쌍 때문에 N 은 전자가 풍부하다. 이쪽이 전자를 내주는 부분이다.\n"
              "상대인 C–Br 탄소도 δ+ 가 아니어서, 2단계에서도 Pd 가 끼어들어야 반응이 시작된다 (Buchwald–Hartwig).")

    S.color_legend(ax, [(S.P_RED, "전자가 풍부한 원자 (음전하)"),
                        (S.P_BLUE, "전자가 부족할 것으로 흔히 표시되는 원자")],
                   y=0.018)
    S.save(fig, OUT)


if __name__ == "__main__":
    main()
