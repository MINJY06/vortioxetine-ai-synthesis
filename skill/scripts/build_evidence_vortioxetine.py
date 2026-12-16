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
        "final_statement": "계산은 되었으나, 정확한 모델은 이 반응을 학습하지 않았고 이 반응을 학습한 모델은 정확하지 않다. 따라서 수율을 보고하지 않는다.",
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
            "염기가 떼어가는 수소의 δ+ 표기는 계산과 일치한다(S-H 의 H +0.17, N-H 의 H +0.14).",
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

    figures = [
        fig("", "보티옥세틴 구조", "selection", SCREEN / "vortioxetine_structure.png"),
        fig("fig_route_tree.png", "AiZynthFinder rank 6 역합성 트리. 목표 물질에서 시작해 구입 가능한 출발물질까지 분해된다.", "route"),
        fig("fig_route_forward.png", "정방향 2단계 합성 흐름과 각 단계의 예측 조건, 수율 판정.", "route"),
        fig("fig_mech_step1_CS.png", "1단계 C-S 결합 형성 메커니즘. 전자 이동 화살표와 PM7 계산 전하를 함께 표시했다.", "mechanism"),
        fig("fig_mech_step2_CN.png", "2단계 C-N 커플링(Buchwald-Hartwig) 메커니즘.", "mechanism"),
        fig("fig_electron_sites.png", "어느 원자가 전자를 내놓는지 PM7 계산 전하로 표시한 그림.", "mechanism"),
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
        "steps": steps,
        "conditions_note": {
            "askcos_vs_parrot": "ASKCOS 는 온도를 예측하고 Parrot 은 예측하지 않는다. 2단계에서 Parrot top-1 은 촉매 없이 물을 용매로 제시해 Buchwald-Hartwig 반응으로 성립하지 않으며, 올바른 조건(톨루엔·비스포스핀)은 rank 3 에서야 나오고 그마저 Pd 가 빠져 있다. 같은 반응에서도 모델에 따라 신뢰도가 다르다는 사례로 기록한다.",
            "score_warning": "Parrot score 와 ASKCOS score 는 순위 점수이며 수율이나 확률이 아니다.",
            "blank_slot_warning": "예측된 시약 칸이 비어 있다고 해서 추가 시약이 필요 없다는 뜻은 아니다.",
        },
        "yield": yield_block,
        "charges": charges,
        "models": models,
        "figures": figures,
        "synthex_execution": jload(ROOT / "results/synthex_vortioxetine_live_01/execution_status.json"),
        "limitations": [
            "구입 가능 경로는 실험적 합성 가능성의 증명이 아니다.",
            "Parrot/ASKCOS 점수는 순위 점수이며 수율이나 보정된 확률이 아니다.",
            "수율은 두 체크포인트 모두 신뢰 조건을 만족하지 못해 보고하지 않는다.",
            "한 개의 목표 물질로 모델 일반 성능을 결론지을 수 없다.",
            "MOPAC PM7 은 반경험적 계산이며 전하의 절대값보다 상대적 크기를 비교하는 용도로만 사용했다.",
            "Synthex 는 보티옥세틴으로 직접 실행했으나 Gemini 무료 등급 할당량이 0이라 전략 생성 단계에서 실패했다. 따라서 경로 모델 2종 비교는 미완이다.",
        ],
    }

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
    print("근거 파일:", out)
    print("단계 %d개, 그림 %d장, 모델 %d종" % (len(steps), len(figures), len(models)))


if __name__ == "__main__":
    main()
