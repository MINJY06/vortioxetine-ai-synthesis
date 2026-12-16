"""조건 예측 모델 2종(Parrot, ASKCOS) 비교 정리."""
import json, sys
from pathlib import Path
import pandas as pd

R = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results/conditions_20261215T182342Z")

NAMES = {'CN(C)C=O':'DMF','CO':'MeOH','CCO':'EtOH','CN1CCCC1=O':'NMP','[K+].[OH-]':'KOH','O':'물',
 'O=C([O-])[O-].[K+].[K+]':'K2CO3','[H-].[Na+]':'NaH','CC(C)(C)[O-].[K+]':'KOtBu',
 'CC(C)(C)[O-].[Na+]':'NaOtBu','Cc1ccccc1':'톨루엔','C1CCOC1':'THF','CS(C)=O':'DMSO','CC#N':'MeCN',
 'c1ccncc1':'피리딘','O=C([O-])[O-].[Cs+].[Cs+]':'Cs2CO3','[Cs+].[Cs+].O=C([O-])[O-]':'Cs2CO3',
 'C1COCCO1':'1,4-다이옥산','[Cu]':'Cu','[Pd]':'Pd','C1COCCOCCOCCOCCOCCO1':'18-crown-6'}


def short(s):
    if not isinstance(s, str) or not s:
        return None
    if s in NAMES:
        return NAMES[s]
    if 'Pd' in s and 'C=Cc1ccccc1' in s:
        return 'Pd(dba)2'
    if s.count('P(') >= 2:
        return '비스포스핀 리간드'
    if s.count('P(') == 1:
        return '포스핀 리간드'
    return s[:28] + ('...' if len(s) > 28 else '')


def main():
    meta = json.loads((R / "steps_meta.json").read_text(encoding="utf-8"))
    pq = pd.read_csv(R / "parrot_conditions.csv")
    pq['rxn_smiles'] = pq['rxn_smiles'].ffill()
    ak = json.loads((R / "askcos_conditions.json").read_text(encoding="utf-8"))["results"]

    out = {"route": meta["source"], "why_rank6": meta["why_rank6"], "steps": []}
    for i, step in enumerate(meta["steps"]):
        rxn = step["rxn"]
        # Parrot (반응 SMILES가 정규화되므로 순서로 대응)
        prows = pq[pq['rxn_smiles'] == pq['rxn_smiles'].unique()[i]].head(3)
        parrot = [{"rank": r['top-k'],
                   "catalyst": short(r['catalyst1']), "solvent": short(r['solvent1']),
                   "reagents": [x for x in [short(r['reagent1']), short(r['reagent2'])] if x],
                   "score": float(r['scores']), "temperature": None}
                  for _, r in prows.iterrows()]
        askcos = []
        for j, rec in enumerate(ak[i]["recommendations"][:3], 1):
            ags = [short(a['smi_or_name']) for a in rec.get('agents', [])]
            ags = [a for a in ags if a and '>>' not in a and a != step['rxn']]
            askcos.append({"rank": f"top-{j}", "agents": ags,
                           "temperature_c": rec.get('temperature'), "score": rec.get('score')})
        out["steps"].append({"n": step["n"], "type": step["type"], "rxn": rxn, "note": step["note"],
                             "parrot_top3": parrot, "askcos_top3": askcos})

    out["comparison"] = {
        "temperature": "Parrot은 온도를 출력하지 않음. ASKCOS는 예측함 -> 온도는 ASKCOS 값을 사용.",
        "step1_agreement": "두 모델 모두 1위에서 Cu 촉매 + 수산화칼륨 염기를 제시해 일치. 교차검증 성립.",
        "step2_divergence": ("Parrot 1위는 용매 '물', 촉매 없음으로 Buchwald-Hartwig에 화학적으로 성립 불가. "
                             "올바른 조건(톨루엔+비스포스핀+Cs2CO3)은 3위이며 Pd 공급원이 누락됨. "
                             "ASKCOS는 1위에서 Pd(dba)2 + BINAP + NaOtBu + 톨루엔, 101.5도를 제시해 문헌 조건과 일치."),
        "lesson": ("경로 예측에서와 동일하게 조건 예측에서도 1순위를 무비판적으로 채택하면 안 된다. "
                   "단 어느 모델의 1순위가 틀리는지는 반응 유형에 따라 달라지므로, "
                   "독립적인 두 모델의 교차 확인이 실질적인 안전장치가 된다."),
    }
    (R / "conditions_summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=" * 76)
    for s in out["steps"]:
        print(f"\n[{s['n']}단계] {s['type']}")
        print(f"  {'':4s} {'Parrot (온도 없음)':46s} {'ASKCOS (온도 포함)'}")
        for k in range(3):
            p, a = s['parrot_top3'][k], s['askcos_top3'][k]
            pstr = f"{p['catalyst'] or '-'} / {p['solvent'] or '-'} / {'+'.join(p['reagents']) or '-'}"
            astr = f"{', '.join(a['agents'][:4]) or '-'}  @{a['temperature_c']:.0f}도"
            print(f"  {k+1}위  {pstr[:46]:46s} {astr[:60]}")
    print("\n" + "=" * 76)
    for k, v in out["comparison"].items():
        print(f"\n[{k}] {v}")


if __name__ == "__main__":
    main()
