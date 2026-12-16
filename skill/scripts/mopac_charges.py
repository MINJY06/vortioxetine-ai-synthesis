# -*- coding: utf-8 -*-
"""MOPAC PM7으로 반응 관련 분자들의 원자별 부분전하를 계산한다.

목적: '어느 원자가 전자를 내주고(전자 풍부) 어느 원자가 받는가(전자 부족)'를
     추측이 아니라 계산값으로 보이기 위함. 보고서 추가점수(MOPAC) 항목.
"""
import json
import subprocess
import sys
from pathlib import Path
from rdkit import Chem
from rdkit.Chem import AllChem

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]
OUTDIR = ROOT / "results" / "charges_20261216"
MOPAC = Path(r"C:/Users/AMOS/miniforge3/envs/mopac-env/Library/bin/mopac.exe")

SPECIES = [
    ("thiophenol",   "Sc1ccccc1Br",                    0, "2-브로모티오페놀 (중성)"),
    ("thiolate",     "[S-]c1ccccc1Br",                -1, "티올레이트 음이온 (염기로 H 제거 후)"),
    ("aryl_iodide",  "Cc1ccc(I)c(C)c1",                0, "1-요오도-2,4-다이메틸벤젠"),
    ("intermediate", "Cc1ccc(Sc2ccccc2Br)c(C)c1",      0, "브로모 싸이오에터 중간체"),
    ("piperazine",   "C1CNCCN1",                       0, "피페라진"),
]


def build_3d(smi):
    mol = Chem.AddHs(Chem.MolFromSmiles(smi))
    AllChem.EmbedMolecule(mol, randomSeed=0xC0FFEE)
    try:
        AllChem.MMFFOptimizeMolecule(mol, maxIters=2000)
    except Exception:
        AllChem.UFFOptimizeMolecule(mol, maxIters=2000)
    return mol


def write_mop(mol, path, charge, title):
    title = "".join(ch if ord(ch) < 128 else "_" for ch in title)  # MOPAC 제목은 ASCII만
    conf = mol.GetConformer()
    lines = [f"PM7 CHARGE={charge} PRECISE", title, ""]
    for a in mol.GetAtoms():
        p = conf.GetAtomPosition(a.GetIdx())
        lines.append(f" {a.GetSymbol():<2s} {p.x:12.6f} 1 {p.y:12.6f} 1 {p.z:12.6f} 1")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


def parse_charges(out_path, n_atoms):
    txt = out_path.read_text(encoding="latin-1").splitlines()
    start = None
    for i, ln in enumerate(txt):
        if "NET ATOMIC CHARGES" in ln:
            start = i
    if start is None:
        raise RuntimeError("전하 섹션을 찾지 못함: " + str(out_path))
    charges, i = [], start + 1
    while i < len(txt) and len(charges) < n_atoms:
        parts = txt[i].split()
        if len(parts) >= 3:
            try:
                idx = int(parts[0]); sym = parts[1]; q = float(parts[2])
                charges.append({"idx": idx - 1, "symbol": sym, "charge": q})
            except ValueError:
                pass
        i += 1
    if len(charges) != n_atoms:
        raise RuntimeError(f"원자 수 불일치 {len(charges)} != {n_atoms}")
    return charges


results = {}
for key, smi, chg, label in SPECIES:
    mol = build_3d(smi)
    mop = OUTDIR / f"{key}.mop"
    write_mop(mol, mop, chg, label)
    r = subprocess.run([str(MOPAC), mop.name], cwd=str(OUTDIR),
                       capture_output=True, text=True, timeout=900)
    out = OUTDIR / f"{key}.out"
    if not out.exists():
        raise RuntimeError(f"{key}: MOPAC 출력 없음. rc={r.returncode}\n{r.stdout}\n{r.stderr}")
    q = parse_charges(out, mol.GetNumAtoms())
    results[key] = {"smiles": smi, "formal_charge": chg, "label": label,
                    "method": "PM7", "charges": q}
    heavy = [c for c in q if c["symbol"] != "H"]
    top = sorted(heavy, key=lambda c: c["charge"])[:3]
    print(f"[{key}] {label}")
    print("   가장 음전하인 원자 3개: " +
          ", ".join(f"{c['symbol']}{c['idx']} {c['charge']:+.3f}" for c in top))

(OUTDIR / "mopac_charges.json").write_text(
    json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
print("\n저장:", OUTDIR / "mopac_charges.json")
