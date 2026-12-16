"""
수율 예측 입력 생성 + YieldBERT 정규화 상수 복원.

목적
----
1) 적용범위 '안' 대조군: Dreher-Doyle FullCV_01 시트의 test 구간(학습에 안 쓰인 행)을
   원 저자 코드(generate_buchwald_hartwig_rxns)로 그대로 반응 SMILES화한다.
   이 구간은 참값(Output)이 있으므로 모델 성능을 직접 검증할 수 있다.
2) 정규화 상수 복원: 학습 스크립트가 labels=(yield-mean)/std 로 표준화했으므로,
   같은 train 구간에서 mean/std를 다시 계산하면 원시 출력을 %로 역변환할 수 있다.
   (launch_buchwald_hartwig_training.py: train=df.iloc[:split-1])
3) 적용범위 '밖': 보티옥세틴 C-N 커플링 단계를 BH 입력 형식에 강제로 끼워넣는다.
   원 코드는 아민 자리가 4-메틸아닐린으로 하드코딩되어 있어 정식 경로가 없다.
   어느 치환이 적용범위를 깨뜨리는지 분리하기 위해 3종을 만든다.
"""
import argparse, json, sys
from pathlib import Path

import pandas as pd
from rdkit import Chem

ROOT = Path(__file__).resolve().parents[1]
XLSX = ROOT / "external/drfp/data/Dreher_and_Doyle_input_data.xlsx"
SHEET, SPLIT = "FullCV_01", 2768   # 체크포인트 이름 FullCV_01_split_2768 과 일치

# 보티옥세틴 rank-6 경로 2단계 (results/screen_20261215T073042872281Z 에서 가져옴)
VORTIO_ARYL_HALIDE = "Cc1ccc(Sc2ccccc2Br)c(C)c1"
VORTIO_AMINE       = "C1CNCCN1"                       # 피페라진: 2차, 지방족, D2
VORTIO_PRODUCT     = "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1"


def canon(s):
    m = Chem.MolFromSmiles(s)
    if m is None:
        raise ValueError(f"RDKit가 파싱 실패: {s}")
    return Chem.MolToSmiles(m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", required=True)
    args = ap.parse_args()
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)

    sys.path.insert(0, str(ROOT / "external/rxn_yields"))
    from rxn_yields.data import generate_buchwald_hartwig_rxns

    df = pd.read_excel(XLSX, sheet_name=SHEET)
    df["rxn"] = generate_buchwald_hartwig_rxns(df)
    train, test = df.iloc[:SPLIT - 1], df.iloc[SPLIT - 1:]

    mean, std = float(train["Output"].mean()), float(train["Output"].std())
    calib = {
        "sheet": SHEET, "split": SPLIT,
        "n_train": int(len(train)), "n_test": int(len(test)),
        "train_mean": mean, "train_std": std,
        "inverse_formula": "yield_percent = raw_prediction * train_std + train_mean",
        "source": "external/rxn_yields/training_scripts/launch_buchwald_hartwig_training.py (L87-90)",
        "note": "학습 시 labels=(yield-mean)/std. mean/std는 train 구간에서만 계산됨.",
    }
    (out / "bh_calibration.json").write_text(json.dumps(calib, ensure_ascii=False, indent=2), encoding="utf-8")

    # --- (A) 적용범위 안: 참값이 있는 test 구간 ---
    ctrl = test[["rxn", "Output"]].rename(columns={"Output": "true_yield_percent"})
    ctrl.to_csv(out / "control_in_domain.csv", index=False, encoding="utf-8")
    (out / "control_in_domain.txt").write_text("\n".join(ctrl["rxn"]) + "\n", encoding="utf-8")

    # --- (B) 적용범위 밖 입력은 scripts/build_ood_inputs.py 가 생성한다 ---
    # 이 스크립트의 초기 버전은 생성물을 잘못 지정했으므로(반응물과 동일 등) 제거했다.
    # 올바른 생성물은 RDKit 템플릿으로 유도해야 하며, 1차 방향족 아민 전용 템플릿이
    # 피페라진에서 발화하지 않는다는 사실 자체가 핵심 증거이므로 별도 스크립트로 분리했다.

    # --- (C) USPTO 체크포인트용: 조건 없는 순수 반응 SMILES ---
    plain = [
        "Sc1ccccc1Br.Cc1ccc(I)c(C)c1>>Cc1ccc(Sc2ccccc2Br)c(C)c1",
        f"{VORTIO_AMINE}.{VORTIO_ARYL_HALIDE}>>{VORTIO_PRODUCT}",
    ]
    (out / "vortioxetine_plain.txt").write_text("\n".join(plain) + "\n", encoding="utf-8")

    print(json.dumps({"calibration": calib, "n_control": len(ctrl),
                      "n_plain": len(plain),
                      "outdir": str(out)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
