"""
적용범위 밖(OOD) 입력을 '생성물까지 화학적으로 올바르게' 만든다.

핵심 관찰
---------
원 저자 코드의 정방향 템플릿은 1차 방향족 아민만 받는다:
    [F,Cl,Br,I]-[c;H0;D3;+0:1](:[c,n:2]):[c,n:3] . [NH2;D1;+0:4]-[c:5] >> ...
피페라진(2차·지방족·D2)에는 이 템플릿이 아예 발화하지 않는다.
=> 생성물을 자동 생성할 수 없어 별도 템플릿을 써야 한다는 사실 자체가
   "BH 입력 형식으로 이 반응을 기술할 수 없다"는 직접 증거다. 결과에 기록한다.

세 변형으로 '무엇이 적용범위를 깨뜨리는지' 분리한다.
  ood_aryl_only : 아릴할라이드만 보티옥세틴 것으로 (아민은 학습된 4-메틸아닐린)
  ood_amine_only: 아민만 피페라진으로 (아릴할라이드는 학습 데이터 것)
  ood_both      : 둘 다 (= 보티옥세틴 실제 C-N 커플링 단계)
"""
import json
from pathlib import Path

import pandas as pd
from rdkit import Chem
from rdkit.Chem import rdChemReactions

ROOT = Path(__file__).resolve().parents[2]
XLSX = ROOT / "external/drfp/data/Dreher_and_Doyle_input_data.xlsx"

PRIMARY_ARYL_AMINE_TPL = '[F,Cl,Br,I]-[c;H0;D3;+0:1](:[c,n:2]):[c,n:3].[NH2;D1;+0:4]-[c:5]>>[c,n:2]:[c;H0;D3;+0:1](:[c,n:3])-[NH;D2;+0:4]-[c:5]'
SECONDARY_CYCLIC_TPL  = '[F,Cl,Br,I]-[c;H0;D3;+0:1](:[c,n:2]):[c,n:3].[NH1;D2;+0:4]>>[c,n:2]:[c;H0;D3;+0:1](:[c,n:3])-[N;D3;+0:4]'

METHYLANILINE = 'Cc1ccc(N)cc1'
PIPERAZINE    = 'C1CNCCN1'
VORTIO_ARYL   = 'Cc1ccc(Sc2ccccc2Br)c(C)c1'
VORTIO_PRODUCT= 'Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1'


def canon(s):
    m = Chem.MolFromSmiles(s)
    if m is None:
        raise ValueError(f"파싱 실패: {s}")
    return Chem.MolToSmiles(m)


def run_tpl(tpl, aryl, amine):
    """템플릿을 돌려 유일 생성물을 반환. 발화하지 않으면 None."""
    rxn = rdChemReactions.ReactionFromSmarts(tpl)
    prods = rxn.RunReactants((Chem.MolFromSmiles(aryl), Chem.MolFromSmiles(amine)))
    smis = {Chem.MolToSmiles(p[0]) for p in prods}
    return sorted(smis)[0] if len(smis) >= 1 else None


def main():
    out = ROOT / "results/yield_20261215T172122Z"
    df = pd.read_excel(XLSX, sheet_name="FullCV_01").iloc[:2767]
    ds_aryl  = canon(str(df["Aryl halide"].mode()[0]))
    ligand   = canon(str(df["Ligand"].mode()[0]))
    base     = canon(str(df["Base"].mode()[0]))
    additive = canon(str(df["Additive"].mode()[0]))
    pd_cat   = canon('O=S(=O)(O[Pd]1~[NH2]C2C=CC=CC=2C2C=CC=CC1=2)C(F)(F)F')

    # 템플릿 발화 여부 기록
    probes = {
        "primary_template_on_methylaniline": run_tpl(PRIMARY_ARYL_AMINE_TPL, ds_aryl, METHYLANILINE),
        "primary_template_on_piperazine":    run_tpl(PRIMARY_ARYL_AMINE_TPL, ds_aryl, PIPERAZINE),
        "secondary_template_on_piperazine":  run_tpl(SECONDARY_CYCLIC_TPL,   ds_aryl, PIPERAZINE),
    }

    specs = [
        ("ood_aryl_only",  VORTIO_ARYL, METHYLANILINE,
         run_tpl(PRIMARY_ARYL_AMINE_TPL, VORTIO_ARYL, METHYLANILINE),
         "아릴할라이드만 보티옥세틴 것으로 교체 (아민은 학습된 4-메틸아닐린)"),
        ("ood_amine_only", ds_aryl, PIPERAZINE,
         run_tpl(SECONDARY_CYCLIC_TPL, ds_aryl, PIPERAZINE),
         "아민만 피페라진으로 교체 (아릴할라이드는 학습 데이터 것)"),
        ("ood_both", VORTIO_ARYL, PIPERAZINE, canon(VORTIO_PRODUCT),
         "둘 다 교체 = 보티옥세틴 실제 C-N 커플링 단계"),
    ]

    variants = []
    for vid, aryl, amine, product, label in specs:
        if product is None:
            raise RuntimeError(f"{vid}: 생성물 생성 실패")
        variants.append({
            "id": vid, "label": label,
            "aryl_halide": canon(aryl), "amine": canon(amine), "product": product,
            "rxn": f"{canon(aryl)}.{amine}.{pd_cat}.{ligand}.{base}.{additive}>>{product}",
        })

    (out / "ood_forced_v2.json").write_text(json.dumps({
        "warning": "BH 입력 형식은 아민 자리가 소스코드에 하드코딩되어 정식 입력 경로가 없음. 아래는 형식을 모방한 강제 주입 문자열.",
        "template_probe": probes,
        "template_finding": ("원 저자 템플릿(1차 방향족 아민 전용)은 피페라진에서 발화하지 않음 -> "
                             "None 이면 BH 데이터 생성 파이프라인으로 이 반응을 표현할 수 없다는 직접 증거"),
        "fixed_conditions": {"ligand": ligand, "base": base, "additive": additive, "pd_catalyst": pd_cat,
                             "dataset_aryl_halide": ds_aryl},
        "variants": variants,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "ood_forced_v2.txt").write_text("\n".join(v["rxn"] for v in variants) + "\n", encoding="utf-8")

    print("=== 템플릿 발화 검사 ===")
    for k, v in probes.items():
        print(f"  {k:38s} -> {v if v else '*** 발화 안 함 (None) ***'}")
    print("\n=== 변형별 생성물 ===")
    for v in variants:
        print(f"  {v['id']:16s} {v['aryl_halide']}  +  {v['amine']}")
        print(f"  {'':16s} -> {v['product']}")


if __name__ == "__main__":
    main()
