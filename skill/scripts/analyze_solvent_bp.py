# -*- coding: utf-8 -*-
"""EPI Suite 가 낸 용매 끓는점과 조건 모델이 제안한 반응 온도를 대조한다.

왜 하는가:
  조건 예측 모델은 용매와 온도를 따로 내놓을 뿐, 그 용매가 그 온도에서 액체로 남아 있는지는
  확인하지 않는다. 반응 온도가 용매의 끓는점보다 높으면 상압에서는 성립할 수 없는 조건이다.
  이 대조는 모델 출력을 '실행 가능한 조건'으로 거르는 역할을 한다. 보고서 추가점수(EPI Suite) 항목.

입력:
  results/episuite_20261216/mpbp_raw.json        (EPI Suite MPBPWIN 원본 출력)
  results/conditions_20261215T182342Z/conditions_summary.json
"""
import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parents[2]
EPI = ROOT / "results/episuite_20261216/mpbp_raw.json"
COND = ROOT / "results/conditions_20261215T182342Z/conditions_summary.json"
OUT = ROOT / "results/episuite_20261216/solvent_vs_temperature.json"

PAT = {
    "exp_bp_c":  re.compile(r"Exp BP \(deg C\):\s*(-?\d+\.?\d*)"),
    "exp_mp_c":  re.compile(r"Exp MP \(deg C\):\s*(-?\d+\.?\d*)"),
    "est_bp_c":  re.compile(r"Boiling Point:\s*(-?\d+\.?\d*) deg C"),
    "est_mp_c":  re.compile(r"Selected MP:\s*(-?\d+\.?\d*) deg C"),
    "cas":       re.compile(r"CAS Num\s*:\s*([\d\-]+)"),
    "exp_name":  re.compile(r"Name\s*:\s*(.+)"),
}
# EPI Suite 가 스스로 "추정 범위 밖"이라고 알리는 경고
OUT_OF_DOMAIN = re.compile(r"outside the estimation domain", re.I)


def parse(raw):
    d = {}
    for k, p in PAT.items():
        m = p.search(raw)
        d[k] = (float(m.group(1)) if k.endswith("_c") else m.group(1).strip()) if m else None
    if d["exp_bp_c"] is not None and d["est_bp_c"] is not None:
        d["bp_estimation_error_c"] = round(d["est_bp_c"] - d["exp_bp_c"], 2)
    d["outside_estimation_domain"] = bool(OUT_OF_DOMAIN.search(raw))

    # 쓸 끓는점을 고른다.
    #   1) 실험 데이터베이스 값이 있으면 그것을 쓴다.
    #   2) 없고 EPI Suite 가 범위 밖이라고 경고했으면 쓰지 않는다. 추정값을 끌어다 쓰면 안 된다.
    #   3) 없고 경고도 없으면 추정값을 쓰되 추정값임을 밝힌다.
    if d["exp_bp_c"] is not None:
        d["bp_used_c"] = d["exp_bp_c"]
        d["bp_source"] = "EPI Suite 실험 데이터베이스"
    elif d["outside_estimation_domain"]:
        d["bp_used_c"] = None
        d["bp_source"] = ("사용 불가 — EPI Suite 에 실험값이 없고, 프로그램 스스로 "
                          f"추정 범위 밖이라고 경고했다(추정값 {d['est_bp_c']} °C 는 쓰지 않는다)")
    else:
        d["bp_used_c"] = d["est_bp_c"]
        d["bp_source"] = "EPI Suite 추정(Stein-Brown)"
    return d


epi = json.loads(EPI.read_text(encoding="utf-8-sig"))
solvents = {}
print("=== EPI Suite MPBPWIN 결과 ===")
print(f"{'용매':<22s}{'실험 bp':>9s}{'추정 bp':>9s}{'추정오차':>9s}{'실험 mp':>9s}")
for r in epi["results"]:
    if not r.get("raw"):
        print(f"  {r['name']}: 실패 - {r.get('error')}")
        continue
    d = parse(r["raw"])
    d.update({"name": r["name"], "smiles": r["smiles"], "used_as": r["used_as"]})
    solvents[r["key"]] = d
    def f(v, u="°C"):
        return f"{v:>6.1f}{u}" if v is not None else "     -   "
    print(f"{r['name']:<22s}{f(d['exp_bp_c'])}{f(d['est_bp_c'])}"
          f"{f(d.get('bp_estimation_error_c'), '°C')}{f(d['exp_mp_c'])}")

# ---- 조건 모델이 제안한 (용매, 온도) 짝 ----------------------------------
cond = json.loads(COND.read_text(encoding="utf-8"))
T1 = cond["steps"][0]["askcos_top3"][0]["temperature_c"]   # 1단계 대표 온도
T2 = cond["steps"][1]["askcos_top3"][0]["temperature_c"]   # 2단계 대표 온도

PAIRS = [
    # (단계, 출처, 용매 key, 온도 °C, 온도 출처)
    (1, "Parrot 1위 용매 + ASKCOS 1위 온도", "dmf",      T1, "ASKCOS 1위"),
    (1, "Parrot 2위 용매 + ASKCOS 1위 온도", "methanol", T1, "ASKCOS 1위"),
    (1, "ASKCOS 3위 (용매·온도 한 쌍)",      "dmf",      cond["steps"][0]["askcos_top3"][2]["temperature_c"], "ASKCOS 3위"),
    (1, "ASKCOS 4위 (용매·온도 한 쌍)",      "dmso",     75.57, "ASKCOS 4위"),
    (2, "ASKCOS 1위 (용매·온도 한 쌍)",      "toluene",  T2, "ASKCOS 1위"),
    (2, "ASKCOS 3위 (용매·온도 한 쌍)",      "dioxane",  cond["steps"][1]["askcos_top3"][2]["temperature_c"], "ASKCOS 3위"),
    (2, "Parrot 1위 용매 + ASKCOS 1위 온도", "water",    T2, "ASKCOS 1위"),
    (2, "Parrot 2위 용매 + ASKCOS 1위 온도", "pyridine", T2, "ASKCOS 1위"),
]

print("\n=== 반응 온도 vs 용매 끓는점 (상압 기준) ===")
checks = []
for step, src, key, temp, tsrc in PAIRS:
    s = solvents[key]
    bp = s["bp_used_c"]
    if bp is None:
        checks.append({
            "step": step, "pairing": src, "solvent": s["name"], "solvent_key": key,
            "temperature_c": round(temp, 2), "temperature_source": tsrc,
            "boiling_point_c": None, "boiling_point_source": s["bp_source"],
            "margin_c": None, "feasible_at_1_atm": None,
            "verdict": "판정 보류 — 이 용매는 EPI Suite 로 끓는점을 얻을 수 없다",
        })
        print(f"  [{step}단계] {src:<34s} {s['name']:<22s} "
              f"{temp:6.1f}°C vs bp      -       {'':>14s}  보류")
        continue
    margin = round(bp - temp, 2)
    ok = margin > 0
    checks.append({
        "step": step, "pairing": src, "solvent": s["name"], "solvent_key": key,
        "temperature_c": round(temp, 2), "temperature_source": tsrc,
        "boiling_point_c": bp, "boiling_point_source": s["bp_source"],
        "margin_c": margin, "feasible_at_1_atm": ok,
        "verdict": ("용매가 액체로 남는다" if ok else
                    "반응 온도가 끓는점보다 높다 — 상압에서는 성립하지 않는다"),
    })
    mark = "OK  " if ok else "불가"
    print(f"  [{step}단계] {src:<34s} {s['name']:<22s} "
          f"{temp:6.1f}°C vs bp {bp:6.1f}°C  여유 {margin:+7.1f}°C  {mark}")

bad = [c for c in checks if c["feasible_at_1_atm"] is False]
held = [c for c in checks if c["feasible_at_1_atm"] is None]
print(f"\n제안 조건 {len(checks)}개 중 상압에서 성립하지 않는 것 {len(bad)}개, 판정 보류 {len(held)}개")
for c in bad:
    print(f"  - {c['step']}단계 {c['pairing']}: {c['solvent']} ({c['boiling_point_c']}°C) "
          f"에서 {c['temperature_c']}°C")

errs = [s["bp_estimation_error_c"] for s in solvents.values()
        if s.get("bp_estimation_error_c") is not None]
mae = sum(abs(e) for e in errs) / len(errs) if errs else None

payload = {
    "tool": epi["tool"], "source": epi["source"], "run_at": epi["run_at"],
    "solvents": solvents,
    "temperature_checks": checks,
    "n_infeasible": len(bad),
    "n_withheld": len(held),
    "out_of_domain_solvents": [k for k, v in solvents.items() if v.get("outside_estimation_domain")],
    "epi_suite_own_accuracy": {
        "n_with_experimental_bp": len(errs),
        "mean_absolute_error_c": round(mae, 2) if mae else None,
        "note": ("EPI Suite 의 끓는점 추정값과 자기 실험 데이터베이스 값의 차이. "
                 "추정 기능 자체의 오차 범위를 보여준다. 대조에는 실험값을 썼다."),
    },
    "interpretation": (
        "조건 예측 모델은 용매와 온도를 각각 내놓을 뿐 둘이 양립하는지 확인하지 않는다. "
        "EPI Suite 끓는점과 맞춰 보면 제안 조건 일부는 상압에서 액체가 남아 있지 않는 온도다. "
        "두 모델을 조합해 쓸 때는 이 대조를 반드시 거쳐야 한다. "
        "한편 EPI Suite 자신도 무기 화합물(물)에 대해서는 추정 범위 밖이라고 경고하고 값을 내놓지 않는 것으로 간주해야 한다. "
        "이 프로젝트에서 수율 모델이 적용범위 밖이라 숫자를 쓰지 않은 것과 같은 상황이다."
    ),
}
OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"\nEPI Suite 자체 추정 오차(실험값 대비 평균) {mae:.2f} °C  (n={len(errs)})")
print("저장:", OUT)
