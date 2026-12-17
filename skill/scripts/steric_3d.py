# -*- coding: utf-8 -*-
"""3차원 입체 접근성 분석: 전하가 같아 보이는 두 자리 중 어느 쪽이 실제로 열려 있는가.

왜 하는가:
  피페라진의 두 질소는 반응 전에 완전히 똑같다(대칭). 그런데 반응은 한 번만 일어나
  한쪽 질소만 아릴기에 붙고 다른 쪽은 그대로 남는다. 왜 두 번 안 붙는가?
  부분전하만 보면 답이 안 나온다. 3차원으로 봐야 한다.
  강의 지시: "반드시 CPK(실제 원자 반지름) 모드로 볼 것."

내는 것:
  - 두 질소의 PM7 부분전하 (전자적 차이)
  - 두 질소의 용매접근표면적 SASA, 탐침 1.4 A(물)와 2.0 A(덩치 큰 시약) 두 가지
  - 주변 4 A 안의 무거운 원자 수 (혼잡도)
  - ball-and-stick 대 CPK 비교 그림

주의:
  Discovery Studio Visualizer 2025 는 이 PC에 설치되어 있다. 다만 GUI 전용이고 자동 실행용
  COM 클래스가 등록되어 있지 않아(ProgID 는 있으나 CLSID 가 비어 있다) 스크립트로 돌릴 수 없다.
  그래서 아래 그림은 RDKit 3차원 좌표를 직접 투영해 그린 것이다. Discovery Studio 결과로
  표기하면 안 된다. DS 로 직접 확인하려면 results/ds_20261216/vortioxetine_3d.mol 을 열고
  우클릭 -> Display Style -> CPK -> Apply 를 누른다.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from rdkit import Chem
from rdkit.Chem import AllChem, GetPeriodicTable
from rdkit.Chem import rdFreeSASA

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[2]
OUTDIR = ROOT / "results" / "steric_20261216"
FIGDIR = ROOT / "report" / "figures"
MOPAC = Path(r"C:/Users/AMOS/miniforge3/envs/mopac-env/Library/bin/mopac.exe")

VORTIOXETINE = "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1"
PT = GetPeriodicTable()

CPK = {"C": "#3f3f46", "H": "#f4f4f5", "N": "#2563eb", "S": "#eab308", "Br": "#7f1d1d"}


def build_3d(smi, seed=0xC0FFEE):
    mol = Chem.AddHs(Chem.MolFromSmiles(smi))
    AllChem.EmbedMolecule(mol, randomSeed=seed)
    AllChem.MMFFOptimizeMolecule(mol, maxIters=5000)
    return mol


def mopac_charges(mol, charge, tag):
    conf = mol.GetConformer()
    lines = [f"PM7 CHARGE={charge} PRECISE", tag, ""]
    for a in mol.GetAtoms():
        p = conf.GetAtomPosition(a.GetIdx())
        lines.append(f" {a.GetSymbol():<2s} {p.x:12.6f} 1 {p.y:12.6f} 1 {p.z:12.6f} 1")
    (OUTDIR / f"{tag}.mop").write_text("\n".join(lines) + "\n", encoding="ascii")
    for stale in (f"{tag}.out", f"{tag}.arc"):
        (OUTDIR / stale).unlink(missing_ok=True)
    subprocess.run([str(MOPAC), f"{tag}.mop"], cwd=str(OUTDIR),
                   capture_output=True, text=True, timeout=1800)
    txt = (OUTDIR / f"{tag}.out").read_text(encoding="latin-1").splitlines()
    start = max(i for i, l in enumerate(txt) if "NET ATOMIC CHARGES" in l)
    q, i = [], start + 1
    while i < len(txt) and len(q) < mol.GetNumAtoms():
        p = txt[i].split()
        if len(p) >= 3:
            try:
                q.append(float(p[2]))
            except ValueError:
                pass
        i += 1
    if len(q) != mol.GetNumAtoms():
        raise RuntimeError(f"{tag}: 전하 개수 불일치 {len(q)}")
    return q


def per_atom_sasa(mol, probe):
    radii = [PT.GetRvdw(a.GetSymbol()) for a in mol.GetAtoms()]
    opts = rdFreeSASA.SASAOpts()
    opts.probeRadius = probe
    rdFreeSASA.CalcSASA(mol, radii, opts=opts)
    return [float(a.GetProp("SASA")) for a in mol.GetAtoms()]


def crowding(mol, idx, cutoff=4.0):
    conf = mol.GetConformer()
    p = conf.GetAtomPosition(idx)
    n = 0
    for a in mol.GetAtoms():
        if a.GetIdx() == idx or a.GetSymbol() == "H":
            continue
        d = conf.GetAtomPosition(a.GetIdx()) - p
        if d.Length() <= cutoff:
            n += 1
    return n


# ---------------------------------------------------------------- 계산
mol = build_3d(VORTIOXETINE)
nitro = [a.GetIdx() for a in mol.GetAtoms() if a.GetSymbol() == "N"]
aryl_n = [i for i in nitro
          if any(n.GetIsAromatic() for n in mol.GetAtomWithIdx(i).GetNeighbors())]
free_n = [i for i in nitro if i not in aryl_n]
if len(aryl_n) != 1 or len(free_n) != 1:
    raise RuntimeError(f"질소 분류 실패: 아릴결합 {aryl_n}, 자유 {free_n}")
i_aryl, i_free = aryl_n[0], free_n[0]

q = mopac_charges(mol, 0, "vortioxetine")
sasa14 = per_atom_sasa(mol, 1.4)
sasa20 = per_atom_sasa(mol, 2.0)

sites = {}
for name, idx, desc in [("N_aryl", i_aryl, "아릴기에 이미 붙은 질소 (1차 커플링 자리)"),
                        ("N_free", i_free, "남아 있는 자유 질소 (2차 커플링 후보)")]:
    sites[name] = {
        "atom_idx": idx, "label": desc,
        "pm7_charge": round(q[idx], 4),
        "sasa_probe_1.4_A2": round(sasa14[idx], 3),
        "sasa_probe_2.0_A2": round(sasa20[idx], 3),
        "heavy_neighbors_within_4A": crowding(mol, idx),
    }

print("=== 보티옥세틴의 두 질소 비교 ===")
for k, v in sites.items():
    print(f"  {k}  {v['label']}")
    print(f"     PM7 전하 {v['pm7_charge']:+.3f}   "
          f"SASA(1.4A) {v['sasa_probe_1.4_A2']:6.2f} A2   "
          f"SASA(2.0A) {v['sasa_probe_2.0_A2']:6.2f} A2   "
          f"4A 이내 무거운 원자 {v['heavy_neighbors_within_4A']}개")

# 참고: 반응 전 피페라진의 두 질소는 서로 같은지 확인
pip = build_3d("C1CNCCN1")
pip_n = [a.GetIdx() for a in pip.GetAtoms() if a.GetSymbol() == "N"]
pq = mopac_charges(pip, 0, "piperazine_ref")
ps = per_atom_sasa(pip, 2.0)
pip_cmp = [{"atom_idx": i, "pm7_charge": round(pq[i], 4),
            "sasa_probe_2.0_A2": round(ps[i], 3)} for i in pip_n]
print("\n=== 반응 전 피페라진 (대조) ===")
for d in pip_cmp:
    print(f"  N{d['atom_idx']}  전하 {d['pm7_charge']:+.3f}   SASA(2.0A) {d['sasa_probe_2.0_A2']:6.2f} A2")


# ---------------------------------------------------------------- 그림
def frame(mol, i_a, i_b):
    """두 질소를 잇는 방향을 가로축에 두고, 분자 몸통이 보이도록 평면을 잡는다."""
    import math
    conf = mol.GetConformer()
    pos = [[conf.GetAtomPosition(i).x, conf.GetAtomPosition(i).y, conf.GetAtomPosition(i).z]
           for i in range(mol.GetNumAtoms())]
    c = [sum(p[k] for p in pos) / len(pos) for k in range(3)]
    pos = [[p[k] - c[k] for k in range(3)] for p in pos]

    def sub(a, b): return [a[k] - b[k] for k in range(3)]
    def dot(a, b): return sum(a[k] * b[k] for k in range(3))
    def norm(a):
        n = math.sqrt(dot(a, a)); return [x / n for x in a]
    def cross(a, b):
        return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]

    u = norm(sub(pos[i_b], pos[i_a]))
    ring = [a.GetIdx() for a in mol.GetAtoms() if a.GetIsAromatic()]
    rc = [sum(pos[i][k] for i in ring) / len(ring) for k in range(3)]
    w = sub(rc, pos[i_a])
    w = [w[k] - dot(w, u) * u[k] for k in range(3)]
    v = norm(w)
    d = cross(u, v)
    return [(dot(p, u), dot(p, v), dot(p, d)) for p in pos]


def limits(mol, pts, i_a, i_b):
    """두 칸이 쓸 공통 눈금 범위. 같은 분자를 나란히 두는 그림이므로 범위가 달라지면
    왼쪽과 오른쪽의 크기가 달라져 비교가 안 된다. 그래서 한 번만 잡아 둘 다 쓴다.

    여백은 거기 실제로 무엇이 있는지 보고 잡는다. 전에는 위쪽을 원자 중심에서 3.6 만큼
    무조건 비웠는데, 이름표는 분자 한가운데 있는 질소 위에 붙으므로 그 띠가 통째로
    빈칸이 되어 분자가 종이에서 작아졌다.
    """
    pad = max(PT.GetRvdw(a.GetSymbol()) for a in mol.GetAtoms())   # 제일 큰 CPK 공
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    top = max(max(ys) + pad, max(pts[i_a][1], pts[i_b][1]) + 3.4 + 0.55)
    return ((min(xs) - pad - 0.3, max(xs) + pad + 0.3),
            (min(ys) - pad - 0.2, top))


def draw(ax, mol, pts, style, i_a, i_b, title, lims):
    order = sorted(range(len(pts)), key=lambda i: pts[i][2])  # 뒤에서 앞으로
    if style == "stick":
        for bd in mol.GetBonds():
            a, b = bd.GetBeginAtomIdx(), bd.GetEndAtomIdx()
            ax.plot([pts[a][0], pts[b][0]], [pts[a][1], pts[b][1]],
                    color="#52525b", lw=2.2, zorder=1, solid_capstyle="round")
    for i in order:
        s = mol.GetAtomWithIdx(i).GetSymbol()
        r = PT.GetRvdw(s) if style == "cpk" else (0.42 if s != "H" else 0.26)
        ax.add_patch(Circle((pts[i][0], pts[i][1]), r,
                            facecolor=CPK.get(s, "#a1a1aa"),
                            edgecolor="#18181b", lw=0.6,
                            zorder=2 + pts[i][2], alpha=1.0))
    # 이름표는 CPK 칸에서 흰 수소 공 위에 떨어진다. 흰 바탕을 깔아야 글자가 읽힌다.
    for i, tag, col in [(i_a, "N(아릴)", "#1d4ed8"), (i_b, "N(자유)", "#15803d")]:
        ax.annotate(tag, (pts[i][0], pts[i][1]),
                    xytext=(pts[i][0], pts[i][1] + 3.4),
                    ha="center", va="center", fontsize=6.8, fontweight="bold", color=col,
                    arrowprops=dict(arrowstyle="-", color=col, lw=1.4,
                                    shrinkA=4, shrinkB=0),
                    bbox=dict(boxstyle="round,pad=0.22", facecolor="white",
                              edgecolor=col, lw=0.7, alpha=0.95),
                    zorder=100)
    ax.set_title(title, fontsize=7.2, pad=6)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_xlim(*lims[0]); ax.set_ylim(*lims[1])


pts = frame(mol, i_aryl, i_free)
lims = limits(mol, pts, i_aryl, i_free)
fig, axes = plt.subplots(1, 2, figsize=(6.0, 3.15))
draw(axes[0], mol, pts, "stick", i_aryl, i_free,
     "ball-and-stick — 두 질소 모두 열려 보인다", lims)
draw(axes[1], mol, pts, "cpk", i_aryl, i_free,
     "CPK (실제 원자 반지름) — 아릴 쪽 질소는 가려진다", lims)
# 큰 제목과 칸 제목이 한 줄 차이로 붙어 글자가 겹쳤다. 큰 제목을 맨 위로 올리고
# 그림판 자체를 내려서 두 줄 사이를 벌린다.
fig.suptitle("보티옥세틴의 두 질소: 같은 전하, 다른 접근성",
             fontsize=10.0, fontweight="bold", y=0.985, va="top")
cap = (f"PM7 전하  N(아릴) {sites['N_aryl']['pm7_charge']:+.3f} / "
       f"N(자유) {sites['N_free']['pm7_charge']:+.3f}      "
       f"SASA(탐침 2.0 Å)  N(아릴) {sites['N_aryl']['sasa_probe_2.0_A2']:.2f} Å$^2$ / "
       f"N(자유) {sites['N_free']['sasa_probe_2.0_A2']:.2f} Å$^2$\n"
       "RDKit 3차원 좌표를 직접 투영해 그린 그림이다. Discovery Studio 출력이 아니다.")
fig.text(0.5, 0.045, cap, ha="center", fontsize=6.2, color="#3f3f46")
fig.subplots_adjust(top=0.80, bottom=0.19, wspace=0.02, left=0.02, right=0.98)
fig.savefig(FIGDIR / "fig_steric_3d.png", dpi=300)
plt.close(fig)
print("\n그림:", FIGDIR / "fig_steric_3d.png")

payload = {
    "molecule": "vortioxetine", "smiles": VORTIOXETINE,
    "geometry": "RDKit ETKDG + MMFF94 최적화",
    "charges_method": "MOPAC PM7",
    "sasa_method": "RDKit rdFreeSASA (Shrake-Rupley), Bondi vdW 반지름",
    "sites": sites,
    "piperazine_before_reaction": pip_cmp,
    "figure": "report/figures/fig_steric_3d.png",
    "tool_note": ("Discovery Studio Visualizer 2025 는 설치되어 있으나 GUI 전용이고 자동 실행용 "
                  "COM 클래스가 등록되어 있지 않아 스크립트로 돌리지 못했다. 보고서의 CPK 그림은 "
                  "RDKit 좌표를 직접 투영해 그린 것이며 Discovery Studio 출력이 아니다. "
                  "Discovery Studio 화면은 사람이 직접 띄워 따로 캡처했고 report/figures/fig_ds_cpk.png 에 있다. "
                  "DS 로 같은 것을 보려면 results/ds_20261216/vortioxetine_3d.mol 을 열고 "
                  "우클릭 -> Display Style -> CPK -> Apply 를 누른다."),
    "ds_input_file": "results/ds_20261216/vortioxetine_3d.mol",
    "ds_atom_numbers_1_based": {"N_aryl": 13, "N_free": 16},
}
(OUTDIR / "steric_3d.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
print("저장:", OUTDIR / "steric_3d.json")
