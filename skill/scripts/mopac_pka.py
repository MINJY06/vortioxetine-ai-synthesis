# -*- coding: utf-8 -*-
"""MOPAC PM7 + COSMO(물)로 탈양성자화 에너지를 구하고, 아는 pKa로 보정해 pKa를 추정한다.

왜 하는가:
  "산과 짝산의 pKa를 비교하면 반응이 어느 쪽으로 얼마나 강하게 일어나는지 알 수 있다."
  → 염기가 그 수소를 실제로 뗄 수 있는 세기인지 숫자로 확인하는 데 쓴다.
  보고서 추가점수(MOPAC) 항목.

방법:
  AH -> A- + H+ 의 생성열 차이(탈양성자화 엔탈피)를 PM7/COSMO 로 구한다.
  절대값은 기체상 기준이라 그대로 pKa가 아니다. 그래서 문헌 pKa를 아는 중성 산들로
  직선을 맞춘 뒤(pKa = a*dH + b) 목표 분자에 적용한다. 보정 품질(R2, 평균오차)도 같이 남긴다.

주의:
  보정 집합은 전부 '중성 산 -> 음이온' 꼴이다. 양이온 산(R2NH2+ -> R2NH)은 전하 종류가
  달라 같은 직선에 올리면 안 된다. 아민 N-H 처럼 보정 범위를 벗어나는 것은 외삽으로
  단정하지 않고 범위 밖이라고 적는다.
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
OUTDIR = ROOT / "results" / "pka_20261216"
MOPAC = Path(r"C:/Users/AMOS/miniforge3/envs/mopac-env/Library/bin/mopac.exe")

# (key, 중성산 SMILES, 떼어낼 수소가 붙은 원자 기호, 문헌 수용액 pKa, 이름)
CALIB = [
    ("acetic_acid",   "CC(=O)O",      "O",  4.76, "아세트산"),
    ("nitrophenol",   "O=[N+]([O-])c1ccc(O)cc1", "O", 7.15, "4-나이트로페놀"),
    ("thiophenol",    "Sc1ccccc1",    "S",  6.62, "티오페놀"),
    ("phenol",        "Oc1ccccc1",    "O", 10.00, "페놀"),
    ("ethanethiol",   "CCS",          "S", 10.61, "에테인싸이올"),
    ("tfe",           "OCC(F)(F)F",   "O", 12.40, "트라이플루오로에탄올"),
    ("methanol",      "CO",           "O", 15.50, "메탄올"),
    ("water",         "O",            "O", 15.70, "물  (OH- 의 짝산)"),
    ("tert_butanol",  "CC(C)(C)O",    "O", 17.00, "tert-뷰탄올 (NaOtBu 의 짝산)"),
]

TARGET = [
    ("bromothiophenol", "Sc1ccccc1Br", "S", "2-브로모티오페놀 (1단계에서 염기가 떼는 S-H)"),
    ("piperazine",      "C1CNCCN1",    "N", "피페라진 N-H (2단계)"),
]


def build_3d(smi):
    mol = Chem.AddHs(Chem.MolFromSmiles(smi))
    AllChem.EmbedMolecule(mol, randomSeed=0xC0FFEE)
    try:
        AllChem.MMFFOptimizeMolecule(mol, maxIters=2000)
    except Exception:
        AllChem.UFFOptimizeMolecule(mol, maxIters=2000)
    return mol


def strip_one_h(mol, heavy_symbol):
    """지정한 원소에 붙은 수소 하나를 떼어 음이온 분자를 만든다."""
    rw = Chem.RWMol(mol)
    for a in rw.GetAtoms():
        if a.GetSymbol() != heavy_symbol:
            continue
        hs = [n.GetIdx() for n in a.GetNeighbors() if n.GetSymbol() == "H"]
        if not hs:
            continue
        a.SetFormalCharge(a.GetFormalCharge() - 1)
        a.SetNoImplicit(True)
        rw.RemoveAtom(hs[0])
        return rw.GetMol()
    raise RuntimeError(f"{heavy_symbol}-H 를 찾지 못함")


HOF = re.compile(r"FINAL HEAT OF FORMATION\s*=\s*(-?\d+\.\d+)")


def heat_of_formation(mol, charge, tag):
    """PM7 + COSMO(물) 로 최적화한 생성열(kcal/mol)."""
    conf = mol.GetConformer()
    lines = [f"PM7 CHARGE={charge} EPS=78.4 PRECISE", tag, ""]
    for a in mol.GetAtoms():
        p = conf.GetAtomPosition(a.GetIdx())
        lines.append(f" {a.GetSymbol():<2s} {p.x:12.6f} 1 {p.y:12.6f} 1 {p.z:12.6f} 1")
    mop = OUTDIR / f"{tag}.mop"
    mop.write_text("\n".join(lines) + "\n", encoding="ascii")
    for stale in (f"{tag}.out", f"{tag}.arc"):
        (OUTDIR / stale).unlink(missing_ok=True)
    r = subprocess.run([str(MOPAC), mop.name], cwd=str(OUTDIR),
                       capture_output=True, text=True, timeout=1800)
    out = OUTDIR / f"{tag}.out"
    if not out.exists():
        raise RuntimeError(f"{tag}: MOPAC 출력 없음 rc={r.returncode}")
    m = HOF.search(out.read_text(encoding="latin-1"))
    if not m:
        raise RuntimeError(f"{tag}: 생성열을 찾지 못함")
    return float(m.group(1))


def deprot(key, smi, sym):
    """탈양성자화 엔탈피 (kcal/mol). 양성자 자체의 항은 모든 분자에 공통이라 뺀다."""
    neutral = build_3d(smi)
    anion = strip_one_h(neutral, sym)
    anion = Chem.AddHs(anion, addCoords=True)   # 좌표 유지
    h_ah = heat_of_formation(neutral, 0, f"{key}_AH")
    h_a = heat_of_formation(anion, -1, f"{key}_A")
    return h_a - h_ah


print("=== 보정 집합: 문헌 pKa 를 아는 중성 산 ===")
rows = []
for key, smi, sym, pka, name in CALIB:
    d = deprot(key, smi, sym)
    rows.append({"key": key, "name": name, "smiles": smi, "site": sym,
                 "lit_pka": pka, "deprot_kcal": round(d, 3)})
    print(f"  {name:<22s} dH {d:8.2f} kcal/mol   문헌 pKa {pka:5.2f}")

# 최소제곱 직선 (numpy 없이)
xs = [r["deprot_kcal"] for r in rows]
ys = [r["lit_pka"] for r in rows]
n = len(xs)
mx, my = sum(xs) / n, sum(ys) / n
sxx = sum((x - mx) ** 2 for x in xs)
sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
a = sxy / sxx
b = my - a * mx
pred = [a * x + b for x in xs]
ss_res = sum((y - p) ** 2 for y, p in zip(ys, pred))
ss_tot = sum((y - my) ** 2 for y in ys)
r2 = 1 - ss_res / ss_tot
mae = sum(abs(y - p) for y, p in zip(ys, pred)) / n
for r, p in zip(rows, pred):
    r["fitted_pka"] = round(p, 2)
    r["residual"] = round(r["lit_pka"] - p, 2)

print(f"\n보정식  pKa = {a:.5f} x dH + {b:.3f}")
print(f"  R2 {r2:.4f} / 평균오차 {mae:.2f} pKa 단위 / 보정 범위 dH {min(xs):.1f} ~ {max(xs):.1f} kcal/mol")

print("\n=== 목표 분자 ===")
targets = []
lo, hi = min(xs), max(xs)
for key, smi, sym, name in TARGET:
    d = deprot(key, smi, sym)
    inside = lo <= d <= hi
    t = {"key": key, "name": name, "smiles": smi, "site": sym,
         "deprot_kcal": round(d, 3), "in_calibration_range": inside,
         "predicted_pka": round(a * d + b, 2)}
    targets.append(t)
    flag = "보정 범위 안" if inside else "보정 범위 밖 -> 외삽, 숫자를 단정하지 않는다"
    print(f"  {name}")
    print(f"     dH {d:8.2f} kcal/mol  추정 pKa {t['predicted_pka']:6.2f}   [{flag}]")

out = {
    "method": "MOPAC PM7 + COSMO(EPS=78.4), AH -> A- 생성열 차이",
    "calibration": {"set": rows, "slope": a, "intercept": b,
                    "r2": r2, "mae_pka": mae,
                    "range_kcal": [lo, hi],
                    "note": "전부 중성 산 -> 음이온. 양이온 산은 전하 종류가 달라 제외했다."},
    "targets": targets,
}
(OUTDIR / "mopac_pka.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
print("\n저장:", OUTDIR / "mopac_pka.json")
