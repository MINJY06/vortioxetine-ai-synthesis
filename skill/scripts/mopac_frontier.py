# -*- coding: utf-8 -*-
"""MOPAC PM7으로 HOMO / LUMO 에너지와 '궤도가 어느 원자에 몰려 있는지'를 계산한다.

왜 하는가:
  - HOMO = 전자가 들어 있는 궤도 중 가장 높은 것 → 전자를 내주는 쪽(친핵체)
  - LUMO = 비어 있는 궤도 중 가장 낮은 것 → 전자를 받는 쪽(친전자체)
  - 둘이 만나는 위치에서 새 결합이 생긴다.
'이 원자가 공격한다'는 주장의 계산 근거로 쓴다. 보고서 추가점수(MOPAC) 항목.

PM7은 NDDO 계열이라 기저함수를 서로 직교한다고 보고 푼다(ZDO 근사).
따라서 한 원자의 계수 제곱합이 곧 그 원자의 궤도 점유율이다. 별도 보정이 필요 없다.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

from rdkit import Chem
from rdkit.Chem import AllChem

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parents[2]
OUTDIR = ROOT / "results" / "frontier_20261216"
MOPAC = Path(r"C:/Users/AMOS/miniforge3/envs/mopac-env/Library/bin/mopac.exe")

SPECIES = [
    ("thiolate",     "[S-]c1ccccc1Br",            -1, "티올레이트 음이온 (1단계 친핵체)"),
    ("aryl_iodide",  "Cc1ccc(I)c(C)c1",            0, "1-요오도-2,4-다이메틸벤젠 (1단계 친전자체)"),
    ("piperazine",   "C1CNCCN1",                   0, "피페라진 (2단계 친핵체)"),
    ("intermediate", "Cc1ccc(Sc2ccccc2Br)c(C)c1",  0, "브로모 싸이오에터 중간체 (2단계 친전자체)"),
]

AO = {"S", "PX", "PY", "PZ", "DX2-Y2", "DXZ", "DZ2", "DYZ", "DXY"}
ROW = re.compile(r"^\s*([A-Za-z0-9\-]+)\s+([A-Za-z]{1,2})\s+(\d+)\s+(.*)$")


def build_3d(smi):
    mol = Chem.AddHs(Chem.MolFromSmiles(smi))
    AllChem.EmbedMolecule(mol, randomSeed=0xC0FFEE)
    try:
        AllChem.MMFFOptimizeMolecule(mol, maxIters=2000)
    except Exception:
        AllChem.UFFOptimizeMolecule(mol, maxIters=2000)
    return mol


def write_mop(mol, path, charge, title):
    title = "".join(c if ord(c) < 128 else "_" for c in title)
    conf = mol.GetConformer()
    lines = [f"PM7 CHARGE={charge} VECTORS PRECISE", title, ""]
    for a in mol.GetAtoms():
        p = conf.GetAtomPosition(a.GetIdx())
        lines.append(f" {a.GetSymbol():<2s} {p.x:12.6f} 1 {p.y:12.6f} 1 {p.z:12.6f} 1")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


def parse(out_path):
    """EIGENVECTORS 블록을 읽어 궤도별 원자 점유율을 돌려준다."""
    txt = out_path.read_text(encoding="latin-1").splitlines()

    filled = next(int(l.split("=")[1]) for l in txt if "NO. OF FILLED LEVELS" in l)
    e_line = next(l for l in txt if "HOMO LUMO ENERGIES" in l)
    e_homo, e_lumo = (float(x) for x in e_line.split("=")[1].split())

    # 마지막 EIGENVECTORS 블록(수렴 후)만 쓴다
    start = max(i for i, l in enumerate(txt) if l.strip() == "EIGENVECTORS")
    pops = {}          # root(1-based) -> {atom_idx(0-based): 계수제곱합}
    cols = []
    for ln in txt[start:]:
        if "NET ATOMIC CHARGES" in ln:
            break
        if "Root No." in ln:
            cols = [int(x) for x in ln.split("Root No.")[1].split()]
            continue
        m = ROW.match(ln)
        if not m or not cols:
            continue
        if m.group(1).upper() not in AO:
            continue
        atom = int(m.group(3)) - 1
        vals = m.group(4).split()
        if len(vals) != len(cols):
            continue
        for root, v in zip(cols, vals):
            pops.setdefault(root, {})
            pops[root][atom] = pops[root].get(atom, 0.0) + float(v) ** 2
    return filled, e_homo, e_lumo, pops


def label(mol, idx):
    a = mol.GetAtomWithIdx(idx)
    nb = "".join(sorted(n.GetSymbol() for n in a.GetNeighbors()))
    return f"{a.GetSymbol()}{idx}(-{nb})"


results = {}
for key, smi, chg, desc in SPECIES:
    mol = build_3d(smi)
    mop = OUTDIR / f"{key}.mop"
    write_mop(mol, mop, chg, desc)
    for stale in (f"{key}.out", f"{key}.arc"):
        (OUTDIR / stale).unlink(missing_ok=True)
    r = subprocess.run([str(MOPAC), mop.name], cwd=str(OUTDIR),
                       capture_output=True, text=True, timeout=1800)
    out = OUTDIR / f"{key}.out"
    if not out.exists():
        raise RuntimeError(f"{key}: MOPAC 출력 없음 rc={r.returncode}\n{r.stdout}\n{r.stderr}")

    filled, e_h, e_l, pops = parse(out)
    homo_root, lumo_root = filled, filled + 1
    if homo_root not in pops or lumo_root not in pops:
        raise RuntimeError(f"{key}: 궤도 {homo_root}/{lumo_root} 를 출력에서 찾지 못함")

    def top(root, n=4):
        items = sorted(pops[root].items(), key=lambda kv: -kv[1])[:n]
        return [{"atom_idx": i, "atom": label(mol, i), "share": round(v, 4)} for i, v in items]

    results[key] = {
        "smiles": smi, "formal_charge": chg, "label": desc, "method": "PM7",
        "n_filled_levels": filled,
        "homo_ev": e_h, "lumo_ev": e_l, "gap_ev": round(e_l - e_h, 4),
        "homo_atoms": top(homo_root), "lumo_atoms": top(lumo_root),
    }
    print(f"[{key}] {desc}")
    print(f"   HOMO {e_h:+.3f} eV / LUMO {e_l:+.3f} eV / 간격 {e_l - e_h:.3f} eV")
    print("   HOMO 몰린 곳: " + ", ".join(f"{d['atom']} {d['share']:.0%}" for d in results[key]["homo_atoms"]))
    print("   LUMO 몰린 곳: " + ", ".join(f"{d['atom']} {d['share']:.0%}" for d in results[key]["lumo_atoms"]))

(OUTDIR / "mopac_frontier.json").write_text(
    json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
print("\n저장:", OUTDIR / "mopac_frontier.json")
