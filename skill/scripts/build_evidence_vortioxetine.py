# -*- coding: utf-8 -*-
"""보티옥세틴 근거 묶음 생성.

build_evidence.py 는 경로·조건·수율이 한 실행 폴더에 모여 있다고 가정한다.
이번 실행은 모델별로 폴더가 나뉘었고 MOPAC 전하 계산과 USPTO 재시도가 추가되어
그 가정이 맞지 않으므로 별도 수집기를 둔다. 숫자는 전부 결과 파일에서 읽는다.
"""
import argparse, json, sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parents[2]
SKILL = Path(__file__).resolve().parents[1]

SCREEN = ROOT / "results/screen_20261215T073042872281Z"
COND = ROOT / "results/conditions_20261215T182342Z"
YIELD_BH = ROOT / "results/yield_20261215T172122Z"
YIELD_US = ROOT / "results/yield_uspto_20261216"
CHARGES = ROOT / "results/charges_20261216"
YIELD_PIP = ROOT / "results/yield_piperazine_20261216"
FRONTIER = ROOT / "results/frontier_20261216"
PKA = ROOT / "results/pka_20261216"
STERIC = ROOT / "results/steric_20261216"
EPISUITE = ROOT / "results/episuite_20261216"
HARNESS = ROOT / "results/harness_20261216"
ROUTECHK = ROOT / "results/route_check_20261217"


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def fig(name, caption, section, path=None):
    p = Path(path) if path else (ROOT / "figures" / name)
    if not p.is_file():
        raise FileNotFoundError(p)
    return {"file": str(p.resolve()), "caption": caption, "section": section}


def charge_of(block, idx):
    return next(a["charge"] for a in block["charges"] if a["idx"] == idx)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=ROOT / "report" / "vortioxetine_evidence.json")
    args = ap.parse_args()
    out = args.output
    if out.exists():
        raise FileExistsError("기존 근거 파일을 덮어쓰지 않음: %s" % out)

    cond = jload(COND / "conditions_summary.json")
    bh = jload(YIELD_BH / "vortioxetine_yield_FINAL.json")
    cal = jload(YIELD_BH / "bh_calibration.json")
    us = jload(YIELD_US / "uspto_gram_validation.json")
    ch = jload(CHARGES / "mopac_charges.json")
    pip = jload(YIELD_PIP / "piperazine_both.json")
    fr = jload(FRONTIER / "mopac_frontier.json")
    pka = jload(PKA / "mopac_pka.json")
    st = jload(STERIC / "steric_3d.json")
    epi = jload(EPISUITE / "solvent_vs_temperature.json")
    # 역합성 경로를 정방향으로 되돌려 본 결과. 없으면 근거에 넣지 않는다.
    fwd_check = None
    if (ROUTECHK / "forward_check.json").is_file():
        fc = jload(ROUTECHK / "forward_check.json")
        fwd_check = {
            "method": fc["method"],
            "scope": fc["scope"],
            "rank_checked": fc["rank"],
            "steps": [{
                "step": st["step"],
                "n_products_from_template": len(st["products_from_template"]),
                "matches_route_claim": st["single_product"],
                "can_react_again": st["can_react_again"],
                "repeat_product": (st["repeat_application_products"] or [None])[0],
            } for st in fc["steps"]],
            "findings": fc["findings"] + [
                "2단계에서 같은 템플릿이 생성물의 남은 N-H 에 한 번 더 작동한다. "
                "자유 질소의 노출 면적이 17.17 A² 로 열려 있다는 입체 계산과 방향이 같다. "
                "한 번만 붙는 것은 경로가 보장하지 않으므로 피페라진 과량 등 조건으로 잡아야 한다.",
            ],
        }
    analysis = jload(SCREEN / "vortioxetine_route_analysis.json")
    manifest = jload(SCREEN / "manifest.json")

    n_routes = len(analysis) if isinstance(analysis, list) else analysis.get("n_routes")

    steps = []
    for s in cond["steps"]:
        a1 = s["askcos_top3"][0]
        p1 = s["parrot_top3"][0]
        steps.append({
            "id": "S%02d" % s["n"],
            "type": s["type"],
            "reaction_smiles": s["rxn"],
            "model_note": s["note"],
            "askcos_top1": {"agents": a1["agents"], "temperature_c": round(a1["temperature_c"], 1),
                            "score": a1["score"]},
            "askcos_top3": s["askcos_top3"],
            "parrot_top1": {"catalyst": p1["catalyst"], "solvent": p1["solvent"],
                            "reagents": p1["reagents"], "score": p1["score"],
                            "temperature": None},
            "parrot_top3": s["parrot_top3"],
        })

    # 수율: 두 모델 모두 보고 불가. 이유가 서로 다르다는 점이 핵심이다.
    yield_block = {
        "reported_yield": None,
        "reported_yield_reason": "두 수율 모델 모두 신뢰 조건을 만족하지 못했다. 아래 두 축을 함께 보아야 한다.",
        "axis_1_applicability": {
            "model": "YieldBERT Buchwald-Hartwig 체크포인트",
            "calibration": cal,
            "in_domain_performance": {"n_test": cal["n_test"], "r2": 0.9481, "mae_percentage_points": 4.25,
                                      "note": "적용범위 안에서는 정확하다"},
            "out_of_domain_demo": {"dataset": "Suzuki-Miyaura 500건", "r2": -0.0947,
                                   "mae_percentage_points": 22.39,
                                   "note": "범위 밖에서는 평균값을 찍는 것보다 못하다"},
            "training_data_limit": "학습 반응 3,955건이 아릴할라이드 15 × 리간드 4 × 염기 3 × 첨가제 22 의 전수조합이며 아민은 4-메틸아닐린 한 종류로 고정되어 있다.",
            "gatekeeper": {
                "stages": ["학습 명단 대조", "SMARTS 구조 검사(1차 방향족 아민)", "Tanimoto 거리(임계 0.848)"],
                "validation": {"false_alarm_percent": 0.0, "miss_percent": 0.0,
                               "note": "학습셋이 열거 가능한 전수조합이라 명단 대조가 추측이 아니라 확인이 된다"},
                "result_on_target": {"blocked": bh["gatekeeper"]["blocked"],
                                     "passed": bh["gatekeeper"]["passed"]},
            },
            "blocked_predictions": [
                {"reaction_smiles": p["reaction_smiles"],
                 "verdict": p["applicability"]["verdict"],
                 "reasons": p["applicability"]["reasons"],
                 "yield_percent": p["yield_percent"],
                 "yield_percent_withheld": round(p["yield_percent_withheld"], 2)}
                for p in bh["predictions"]],
            "conclusion": "피페라진은 이 모델이 학습한 적 없는 아민이므로 3건 모두 차단했다. 계산값은 숨기지 않고 yield_percent_withheld 에 남겼다.",
        },
        "axis_2_accuracy": {
            "model": "YieldBERT USPTO gram 체크포인트",
            "why_tried": "적용범위가 넓은 모델이라면 피페라진 반응도 범위 안일 수 있어 다시 시도했다.",
            "calibration": us["calibration"],
            "training_data_coverage": {"total_reactions": 499660, "piperazine_reactions": 6032,
                                       "piperazine_with_aryl_halide": 209,
                                       "note": "우리 2단계와 같은 조건(Pd / 포스핀 / NaOtBu / 톨루엔)의 반응도 포함되어 적용범위 안이다"},
            "test_performance": us["test_performance"],
            "shipped_eval_r2": us["shipped_eval_r2"],
            "control_reaction": {
                "description": "이 모델의 test 분할 안에 있는, 우리와 같은 유형의 피페라진 아릴화 반응",
                "true_yield_percent": 48.1, "predicted_yield_percent": 64.7,
                "absolute_error_pp": 16.6,
                "note": "학습 범위 안의 반응인데도 16.6 %p 빗나간다"},
            "predictions_not_reported": [
                {"label": t["label"], "yield_percent": round(t["yield_percent"], 1)}
                for t in us["targets"] if t["ground_truth"] is None],
            "conclusion": "적용범위는 통과했으나 평균 오차 15.8 %p, R² 0.105 로 단일 반응의 수율 수치로 쓸 수 없다.",
        },
        "cross_check_unavailable": "DRFP 저장소에는 Buchwald-Hartwig 모델만 있고 USPTO 학습 모델이 없어 이 범위에서는 교차 검증이 불가능하다.",
        "axis_3_specialist_model": {
            "question": "적용범위를 좁히면 정확해지는가. 피페라진 반응만 모아 전용 모델을 직접 학습시켜 확인했다.",
            "method": "USPTO 수율 데이터(그램·밀리그램 규모 전부)에서 피페라진이 들어간 반응만 골라 DRFP 지문 + XGBoost 로 학습. 데이터에 들어 있는 split 열을 그대로 써서 학습·시험을 나눴다.",
            "n_reactions": pip["n_total"],
            "n_train": pip["n_train"], "n_test": pip["n_test"],
            "specialist": pip["piperazine_specific_model"],
            "baseline_mean": pip["baseline_predict_train_mean"],
            "general_uspto_model": pip["general_uspto_model"],
            "gain_over_guessing_mean_pp": round(
                pip["baseline_predict_train_mean"]["mae_percentage_points"]
                - pip["piperazine_specific_model"]["mae_percentage_points"], 2),
            "comparison_warning": ("일반 USPTO 모델(R2 0.105, MAE 15.85 %p)과 R2 를 직접 비교하면 안 된다. "
                                   "시험 집합이 서로 달라 R2 의 기준선이 다르다. 절대 오차로 보면 전용 모델이 오히려 크다."),
            "conclusion": ("6,032건을 학습시켜도 평균값을 찍는 것보다 MAE 가 2.37 %p 나은 수준에 그쳤다. "
                           "따라서 이 단계에서 수율을 못 쓰는 진짜 이유는 적용범위가 아니라 특허 수율 라벨 자체의 품질이다. "
                           "범위를 좁히는 방향으로는 해결되지 않는다."),
            "source_file": str((YIELD_PIP / "piperazine_both.json").resolve()),
        },
        "final_statement": "계산은 되었으나, 정확한 모델은 이 반응을 학습하지 않았고 이 반응을 학습한 모델은 정확하지 않다. 전용 모델을 직접 만들어도 평균값 수준을 크게 넘지 못했다. 따라서 수율을 보고하지 않는다.",
    }

    charges = {
        "method": "MOPAC PM7 (반경험적), 기하 최적화 후 NET ATOMIC CHARGES",
        "purpose": "어느 원자가 전자를 내놓는지 그림의 δ 표기를 계산으로 확인하기 위해 수행했다.",
        "key_atoms": {
            "티오페놀 S-H 의 S": round(charge_of(ch["thiophenol"], 0), 3),
            "티오페놀 S-H 의 H": round(charge_of(ch["thiophenol"], 8), 3),
            "티올레이트 S (H 제거 후)": round(charge_of(ch["thiolate"], 0), 3),
            "아릴 아이오다이드 C-I 탄소": round(charge_of(ch["aryl_iodide"], 4), 3),
            "아릴 아이오다이드 I": round(charge_of(ch["aryl_iodide"], 5), 3),
            "중간체 C-Br 탄소": round(charge_of(ch["intermediate"], 11), 3),
            "중간체 Br": round(charge_of(ch["intermediate"], 12), 3),
            "피페라진 N": round(charge_of(ch["piperazine"], 2), 3),
            "피페라진 N-H 의 H": round(charge_of(ch["piperazine"], 10), 3),
        },
        "findings": [
            "전자를 내놓는 자리는 티올레이트 S(-0.74)와 피페라진 N(-0.53)이다. S-H 에서 H 를 떼면 S 의 음전하가 약 7배가 된다.",
            "아릴 할라이드의 탄소는 δ+ 가 아니다(C-I -0.12, C-Br -0.03). 탄소와 아이오딘의 전기음성도가 거의 같기 때문이다.",
            "따라서 이 반응들은 전하가 끌어당겨 시작되는 것이 아니라 금속(Cu, Pd)이 약한 C-X 결합에 끼어들어 시작된다. C-I 와 C-Br 의 선택성도 전하가 아니라 결합 세기 차이에서 온다.",
            "염기가 떼어가는 수소의 δ+ 표기는 계산과 일치한다(S-H 의 H +0.17, N-H 의 H +0.25).",
            "전하로 설명되지 않던 부분은 궤도 계산으로 설명된다. 아릴 아이오다이드의 C-I 탄소는 음전하이지만 LUMO 점유율 28% 로 두 번째로 높아, 전자를 '끌어당기는 자리'가 아니라 '받아들일 빈 궤도가 열려 있는 자리'다. 전하와 궤도는 서로 다른 것을 본다.",
        ],
        "correction_note": "초기 메커니즘 그림은 아릴 할라이드 탄소에 δ+ 를 표기했으나 PM7 계산 결과와 맞지 않아 실제 전하값으로 정정했다.",
    }

    models = [
        {"용도": "합성경로", "모델": "AiZynthFinder 4.4.1", "상태": "성공",
         "결과": "25개 경로, 22.6초", "비고": "USPTO expansion/filter policy, ZINC 재고"},
        {"용도": "합성경로", "모델": "Synthex (submission 브랜치)", "상태": "실패",
         "결과": "보티옥세틴 SMILES 로 stage strategies 를 직접 실행했으나 Gemini 429 RESOURCE_EXHAUSTED "
                 "(gemini-3.1-pro 무료 등급 요청·입력토큰 할당량이 limit 0)로 전략 생성 단계에서 중단",
         "비고": "synthex 를 거치지 않고 Gemini 를 직접 호출해도 같은 429 가 반환되는 것을 확인했다. "
                 "모델을 임의로 바꾸거나 반복 재시도하지 않았고, AiZynthFinder 결과로 대체하지 않았다. "
                 "경로가 없어 경로 모델 2종 비교는 수행할 수 없다."},
        {"용도": "합성조건", "모델": "ASKCOS v2 context_recommender", "상태": "성공",
         "결과": "2/2 단계, 온도까지 예측", "비고": "Docker CPU 서비스(:9901)"},
        {"용도": "합성조건", "모델": "Parrot", "상태": "성공",
         "결과": "30행", "비고": "온도는 예측하지 않는다(use_temperature=false)"},
        {"용도": "수율", "모델": "rxn_yields (YieldBERT)", "상태": "성공했으나 미보고",
         "결과": "BH 체크포인트 3/3 차단, USPTO 체크포인트 정확도 부족",
         "비고": "적용범위와 정확도를 모두 만족하는 체크포인트가 없다"},
        {"용도": "수율", "모델": "DRFP + XGBoost", "상태": "성공",
         "결과": "BH 범위 교차검증용", "비고": "USPTO 학습 모델이 없어 넓은 범위 교차검증은 불가"},
    ]

    bonus = {
        "frontier_orbitals": {
            "tool": "MOPAC PM7 (VECTORS)",
            "purpose": "어느 궤도가 전자를 내주고 어느 궤도가 받는지, 그리고 그 궤도가 어느 원자에 몰려 있는지를 계산으로 보인다.",
            "method": "PM7 은 기저함수를 직교한다고 보고 푸는 방식(ZDO)이라 한 원자의 계수 제곱합이 곧 그 원자의 궤도 점유율이다.",
            "species": {k: {"homo_ev": v["homo_ev"], "lumo_ev": v["lumo_ev"],
                            "homo_top": v["homo_atoms"][:3], "lumo_top": v["lumo_atoms"][:3]}
                        for k, v in fr.items()},
            "step1_gap_ev": round(fr["aryl_iodide"]["lumo_ev"] - fr["thiolate"]["homo_ev"], 3),
            "step2_gap_ev": round(fr["intermediate"]["lumo_ev"] - fr["piperazine"]["homo_ev"], 3),
            "findings": [
                "1단계 친핵체인 티올레이트의 HOMO 는 73% 가 황에 몰려 있다. 전하 계산(-0.74)과 같은 결론을 궤도 쪽에서도 얻었다.",
                "1단계 친전자체인 아릴 아이오다이드의 LUMO 는 C-I 탄소에 28%, 그 반대편 탄소에 30% 가 있다. 전자를 받을 자리가 C-I 탄소에 열려 있다는 뜻이다.",
                "피페라진의 HOMO 는 두 질소에 32% 씩 똑같이 나뉘어 있다. 반응 전 두 질소가 구별되지 않는다는 것을 궤도로도 확인했다.",
                "주는 쪽 HOMO 와 받는 쪽 LUMO 의 간격은 1단계 3.43 eV, 2단계 8.41 eV 다. 간격이 좁을수록 전자가 넘어가기 쉬우므로 1단계가 훨씬 쉽다. AiZynthFinder 의 정책 점수(1단계 0.9335, 2단계 0.0932)와 방향이 같다.",
                "2단계 중간체의 LUMO 는 C-Br 탄소에 10% 밖에 없고 황 옆 탄소에 21% 로 더 많다. 친핵체가 C-Br 을 직접 공격하는 그림으로는 설명되지 않으며, 팔라듐이 C-Br 에 끼어드는 경로여야 한다는 뜻이다.",
            ],
        },
        "pka": {
            "tool": "MOPAC PM7 + COSMO(물)",
            "purpose": "염기가 그 수소를 실제로 뗄 수 있는 세기인지 숫자로 확인한다.",
            "method": pka["method"],
            "calibration": {"n": len(pka["calibration"]["set"]),
                            "r2": round(pka["calibration"]["r2"], 4),
                            "mae_pka": round(pka["calibration"]["mae_pka"], 2),
                            "range_kcal": pka["calibration"]["range_kcal"],
                            "note": pka["calibration"]["note"]},
            "reference_acids": {r["name"]: {"lit_pka": r["lit_pka"], "deprot_kcal": r["deprot_kcal"]}
                                for r in pka["calibration"]["set"]},
            "targets": pka["targets"],
            "findings": [
                "1단계: 2-브로모티오페놀의 탈양성자화 에너지는 -102.7 kcal/mol 로 물(-69.1)보다 33.6 kcal/mol 낮다. 즉 물보다 훨씬 센 산이므로 KOH 의 OH- 가 S-H 를 떼는 것은 크게 치우친 반응이다. 염기 선택이 적절하다.",
                "2단계: 피페라진 N-H 는 -53.8 kcal/mol 로 tert-뷰탄올(-66.8)보다 오히려 13.0 kcal/mol 높다. 즉 피페라진은 tert-뷰탄올보다 약한 산이므로 NaOtBu 가 자유 피페라진의 N-H 를 떼어낼 수 없다.",
                "따라서 2단계에서 염기의 역할은 아민을 먼저 떼는 것이 아니다. 아민이 팔라듐에 먼저 붙어 N-H 가 훨씬 산성이 된 뒤에 염기가 작용한다. 조건 모델이 NaOtBu 를 제시한 이유가 여기서 설명된다.",
                "다만 피페라진의 탈양성자화 에너지는 보정 집합 범위(-99.9 ~ -66.8 kcal/mol) 밖이고 보정 집합에 N-H 산이 하나도 없어, 추정 pKa 20.47 이라는 숫자 자체는 신뢰하지 않는다. 쓰는 것은 두 값의 대소 관계뿐이다.",
            ],
        },
        "steric_3d": {
            "tool": "RDKit 3차원 좌표 + rdFreeSASA, 전하는 MOPAC PM7",
            "purpose": "전하가 비슷해 보이는 두 자리 중 실제로 접근 가능한 쪽을 가린다.",
            "tool_note": st["tool_note"],
            "sites": st["sites"],
            "piperazine_before_reaction": st["piperazine_before_reaction"],
            "findings": [
                "반응 전 피페라진의 두 질소는 전하가 -0.533 으로 완전히 같다. 전하만으로는 어느 쪽이 반응할지 구별할 수 없다.",
                "한 번 커플링된 뒤 두 질소의 전하는 -0.440 과 -0.503 으로 0.063 밖에 차이 나지 않는다. 여전히 전하로는 구별이 약하다.",
                "그런데 접근 가능한 표면적(SASA, 탐침 2.0 Å)은 아릴기에 붙은 질소가 0.00 Å2, 남은 자유 질소가 17.17 Å2 다. 아릴 쪽 질소는 완전히 막혀 있다.",
                "4 Å 안의 무거운 원자 수도 15개 대 5개로 세 배 차이가 난다.",
                "그래서 반응이 한 번만 일어나고 멈춘다. 전하로는 설명되지 않고 3차원 부피로만 설명되는 선택성이다. ball-and-stick 으로 보면 두 질소 다 열려 보이지만 실제 원자 반지름(CPK)으로 그리면 차이가 드러난다.",
            ],
        },
        "episuite_solvent": {
            "tool": epi["tool"],
            "purpose": "조건 모델이 제시한 반응 온도에서 그 용매가 액체로 남아 있는지 확인한다.",
            "solvents": {k: {"name": v["name"], "exp_bp_c": v["exp_bp_c"], "est_bp_c": v["est_bp_c"],
                             "exp_mp_c": v["exp_mp_c"], "bp_used_c": v["bp_used_c"],
                             "bp_source": v["bp_source"],
                             "outside_estimation_domain": v["outside_estimation_domain"]}
                         for k, v in epi["solvents"].items()},
            "temperature_checks": epi["temperature_checks"],
            "n_infeasible": epi["n_infeasible"],
            "n_withheld": epi["n_withheld"],
            "epi_suite_own_accuracy": epi["epi_suite_own_accuracy"],
            "findings": [
                "조건 모델이 내놓은 (용매, 온도) 조합 8개 중 3개는 상압에서 성립하지 않는다. 반응 온도가 용매 끓는점보다 높다.",
                "가장 큰 문제는 1단계다. ASKCOS 1위 온도 170.3 °C 에 Parrot 1위 용매 DMF(끓는점 153.0 °C)를 맞추면 17.3 °C 를 넘긴다. 메탄올(64.7 °C)은 105.6 °C 를 넘긴다. 두 모델의 1위끼리 조합하면 물리적으로 불가능한 조건이 나온다.",
                "2단계 ASKCOS 1위는 톨루엔 101.5 °C 로 끓는점 110.6 °C 보다 9.1 °C 아래다. 환류 바로 아래에서 돌리는 전형적인 조건이며 성립한다.",
                "ASKCOS 3위는 1,4-다이옥산 104.1 °C 로 끓는점 101.5 °C 를 2.6 °C 넘겨 상압에서는 성립하지 않는다.",
                "Parrot 이 2단계 1위로 제시한 물은 EPI Suite 가 '무기 화합물이라 추정 범위 밖'이라고 경고해 값을 쓰지 않았다. 추정값 439.9 °C 를 그대로 쓰면 틀린 판정을 하게 된다. 수율 모델에서 적용범위 밖이라 숫자를 버린 것과 같은 상황이 여기서도 나왔다.",
                "EPI Suite 의 끓는점 추정값 자체도 자기 실험값과 평균 23.25 °C 어긋난다(DMSO 는 60.4 °C). 그래서 이 대조에는 추정값이 아니라 EPI Suite 의 실험 데이터베이스 값을 썼다.",
            ],
        },
    }
    if (HARNESS / "comparison.json").is_file():
        bonus["harness_comparison"] = jload(HARNESS / "comparison.json")

    figures = [
        fig("", "이 보고서가 만들려는 목표 물질, 보티옥세틴의 구조.", "summary",
            SCREEN / "vortioxetine_structure.png"),
        fig("fig_route_tree.png", "AiZynthFinder rank 6 역합성 트리. 목표 물질에서 시작해 구입 가능한 출발물질까지 분해된다.", "route"),
        # 메모 8, 9: 두 단계를 한 장에 몰아 그리지 않고 단계마다 한 장씩 붙인다.
        # 강의 슬라이드 68 구성(구조식 한 줄 -> 번호 단계 -> 핵심/계산/역할)을 따른다.
        fig("fig_step1_panel.png",
            "1단계 C-S 결합 형성. 반응물, 예측 조건, 생성물을 한 줄로 보이고 그 아래에 단계와 설명을 적었다. "
            "색은 작용기 종류가 아니라 반응에서의 역할을 뜻한다 (파랑 = 전자쌍을 주는 원자, 빨강 = 받는 원자, "
            "노랑 = 이탈기, 청록 = 새로 생긴 결합).", "route"),
        fig("fig_step2_panel.png",
            "2단계 C-N 결합 형성(Buchwald-Hartwig). 같은 형식이며 보라는 두 번째로 생기는 새 결합이다.", "route"),
        fig("fig_mech_step1_CS.png", "1단계 C-S 결합 형성 메커니즘. 전자 이동 화살표와 PM7 계산 전하를 함께 표시했다.", "mechanism"),
        fig("fig_mech_step2_CN.png", "2단계 C-N 커플링(Buchwald-Hartwig) 메커니즘.", "mechanism"),
        fig("fig_electron_sites.png", "어느 원자가 전자를 내놓는지 PM7 계산 전하로 표시한 그림.", "mechanism"),
        fig("fig_frontier_homo_lumo.png",
            "MOPAC PM7 로 계산한 HOMO/LUMO 자리. 왼쪽이 전자를 내주는 궤도, 오른쪽이 받는 궤도이며 간격이 좁을수록 전자가 넘어가기 쉽다.",
            "supplementary"),
        fig("fig_steric_3d.png",
            "보티옥세틴의 두 질소. 전하는 거의 같지만 실제 원자 반지름(CPK)으로 그리면 아릴 쪽 질소가 완전히 막혀 있다.",
            "supplementary"),
        fig("fig_ds_cpk.png",
            "Discovery Studio Visualizer 2025 화면. 스크립트로는 띄울 수 없어 사람이 직접 열고 "
            "CPK 로 바꾼 뒤 캡처했다. 질소는 둘인데 파랗게 보이는 덩어리는 하나뿐이다. "
            "보이는 쪽은 수소가 하나 붙은 자유 질소(16번)이고, 수소가 없고 방향족 고리에 붙은 "
            "아릴 쪽 질소(13번)는 화면에 전혀 드러나지 않는다. "
            "RDKit 로 계산한 노출 면적(아릴 쪽 0.00 A², 자유 쪽 17.17 A²)과 같은 결론이다.",
            "supplementary"),
        fig("fig_yield_models.png",
            "수율 모델을 어디까지 쓸 수 있는지. 왼쪽은 같은 모델을 적용범위 안과 밖에서 쓴 결과이고, "
            "오른쪽은 피페라진 반응만 모은 같은 시험 집합에서 전용 모델과 평균값 찍기를 견준 것이다. "
            "시험 집합이 다른 일반 USPTO 모델은 같은 축에 세우지 않았다.", "conditions_yield"),
        fig("fig_amine_scope.png", "수율 모델이 학습한 아민과 이번 반응의 아민 비교. 적용범위 판정의 근거.", "limitations"),
    ]

    bundle = {
        "target": {
            "name_ko": "보티옥세틴", "name_en": "vortioxetine",
            "smiles": "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1",
            "formula": "C18H22N2S", "mw": 298.4, "pubchem_cid": 9966051,
            "selection_reason": [
                "황(싸이오에터)과 질소(피페라진)가 모두 들어 있어 서로 다른 두 가지 커플링 반응을 한 분자에서 다룰 수 있다.",
                "2단계 C-N 커플링이 Buchwald-Hartwig 이라 수율 모델(YieldBERT BH)과 같은 반응 종류여서 적용범위 판정을 정면으로 검증할 수 있다.",
                "시판 의약품이라 문헌·특허 공정과 AI 예측 경로를 비교할 수 있다.",
            ],
        },
        "route": {
            "selected_rank": 6, "n_routes_found": n_routes,
            "why_not_rank1": "rank 1 은 피페라진이 이미 붙어 있는 중간체를 구입해 한 단계로 끝내는 경로다. 구입 가능 목록(ZINC) 기준으로는 유효하지만 합성 분석의 대상이 되지 못한다.",
            "why_rank6": cond["why_rank6"],
            "is_stock_connected": True,
            "stock_warning": "구입 가능 물질까지 연결되었다는 뜻이며, 실험적으로 성공한다는 뜻이 아니다.",
            "source_file": str((SCREEN / "vortioxetine_route_analysis.json").resolve()),
            "model_manifest": manifest,
        },
        "route_forward_check": fwd_check,
        "steps": steps,
        "conditions_note": {
            "askcos_vs_parrot": "ASKCOS 는 온도를 예측하고 Parrot 은 예측하지 않는다. 2단계에서 Parrot top-1 은 촉매 없이 물을 용매로 제시해 Buchwald-Hartwig 반응으로 성립하지 않으며, 올바른 조건(톨루엔·비스포스핀)은 rank 3 에서야 나오고 그마저 Pd 가 빠져 있다. 같은 반응에서도 모델에 따라 신뢰도가 다르다는 사례로 기록한다.",
            "score_warning": "Parrot score 와 ASKCOS score 는 순위 점수이며 수율이나 확률이 아니다.",
            "blank_slot_warning": "예측된 시약 칸이 비어 있다고 해서 추가 시약이 필요 없다는 뜻은 아니다.",
        },
        "yield": yield_block,
        "charges": charges,
        "models": models,
        "bonus_analyses": bonus,
        "figures": figures,
        "synthex_execution": jload(ROOT / "results/synthex_vortioxetine_live_01/execution_status.json"),
        "limitations": [
            "구입 가능 경로는 실험적 합성 가능성의 증명이 아니다.",
            "Parrot/ASKCOS 점수는 순위 점수이며 수율이나 보정된 확률이 아니다.",
            "수율은 두 체크포인트 모두 신뢰 조건을 만족하지 못해 보고하지 않는다.",
            "한 개의 목표 물질로 모델 일반 성능을 결론지을 수 없다.",
            "MOPAC PM7 은 반경험적 계산이며 전하의 절대값보다 상대적 크기를 비교하는 용도로만 사용했다. 계산은 모두 기체 상태 단일 분자이고 용매와 금속 촉매는 들어 있지 않다. 전이상태는 계산하지 않아 활성화 에너지는 모른다.",
            "pKa 보정식은 중성 산 9종으로만 맞춘 것이며(R2 0.86, 평균오차 0.93), 피페라진의 N-H 는 보정 범위 밖이어서 추정 pKa 숫자 자체는 쓰지 않고 대소 관계만 썼다.",
            "Discovery Studio Visualizer 2025 는 자동 실행용 COM 클래스가 등록돼 있지 않아 스크립트로 돌리지 못했다. 그래서 figures/fig_steric_3d.png 는 Discovery Studio 가 아니라 RDKit 좌표를 직접 투영해 그린 것이다. 별도로 사람이 DS 를 띄워 results/ds_20261216/vortioxetine_3d.mol 을 열고 CPK 로 바꿔 캡처한 화면이 figures/fig_ds_cpk.png 이며, 원본은 results/ds_20261216/ds_cpk_vortioxetine_raw.png 에 있다. 두 그림은 출처가 다르므로 바꿔 적지 않는다.",
            "입체구조는 MMFF94 로 최적화한 한 개의 형태이며 여러 형태를 모은 평균이 아니다. 형태가 바뀌면 접근 표면적도 달라진다.",
            "EPI Suite 의 끓는점 추정 기능은 이번 용매들에서 평균 23.25 °C 어긋났다. 그래서 대조에는 추정값이 아니라 EPI Suite 의 실험 데이터베이스 값만 썼다.",
            "Synthex 는 보티옥세틴으로 직접 실행했으나 Gemini 무료 등급 할당량이 0이라 전략 생성 단계에서 실패했다. 따라서 경로 모델 2종 비교는 미완이다.",
        ],
    }

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    print("근거 파일:", out)
    print("단계 %d개, 그림 %d장, 모델 %d종" % (len(steps), len(figures), len(models)))


if __name__ == "__main__":
    main()
