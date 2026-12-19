# -*- coding: utf-8 -*-
"""보고서의 뼈대. 절 차례, 문단 자리, 표와 그림의 위치를 여기서 고정한다.

왜 이 파일이 있는가
-------------------
예전에는 절 제목도 문단 수도 표·그림의 자리도 모두 Solar 가 정했다. 그래서 돌릴 때마다
다른 모양의 보고서가 나왔고, 같은 내용을 두 절에서 또 말하거나 표가 엉뚱한 절에 붙었다.

이제 뼈대는 파이썬이 정하고 Solar 는 **문단의 문장만** 쓴다. 문단 자리마다 무엇을 말해야
하는지(brief)를 적어 두고, 검사기가 자리 수를 정확히 맞추는지 확인한다. 그래서 돌릴 때마다
절 차례, 표 12 개, 그림 13 장, 번호, 결론은 똑같이 나오고 문장 표현만 달라진다.

블록 종류
---------
("p",  슬롯이름, 이 문단이 말해야 하는 것)   본문 문단 한 개 — Solar 가 쓴다
("li", 슬롯이름, 이 항목이 말해야 하는 것)   번호 목록 항목 한 개 — Solar 가 쓴다
("h2", 소제목)                               소제목 — 고정
("table", 표이름)                            표 — 파이썬이 그린다
("fig", 그림이름)                            그림 — 파이썬이 붙인다
표와 그림의 번호는 render 가 나오는 차례대로 매긴다. 번호를 손으로 적지 않는다.
"""
from pathlib import Path

# 절 차례. 참고문헌은 Solar 가 쓰지 않고 파이썬이 그대로 찍는다.
SECTIONS = ["summary", "selection", "route", "conditions", "yield",
            "plan", "limits", "models", "extra"]

# 절 제목도 고정한다. 예전에는 Solar 가 지어서 매번 달랐다.
HEADINGS = {
    "summary": "요약",
    "selection": "1. 선택한 물질과 이유",
    "route": "2. 합성 경로",
    "conditions": "3. 합성 조건",
    "yield": "4. 산출율(수율)",
    "plan": "5. 합성 실험에 대한 결론",
    "limits": "6. 모델의 성능과 한계",
    "models": "7. 사용한 모델과 설정",
    "extra": "8. 추가 분석",
    "references": "참고문헌",
}

LAYOUT = {
    # ── 요약 ────────────────────────────────────────────────────────────
    "summary": [
        ("p", "purpose"),
        ("p", "route"),
        ("p", "split"),
        ("p", "verdict"),
    ],
    # ── 1. 선택한 물질과 이유 ─────────────────────────────────────────────────
    "selection": [
        ("p", "identity"),
        ("p", "why"),
        ("fig", "structure"),
    ],
    # ── 2. 합성 경로 ──────────────────────────────────────────────────────
    "route": [
        ("p", "rank_choice"),
        ("p", "two_steps"),
        ("table", "route_steps"),
        ("p", "stock"),
        ("fig", "route_tree"),
        ("h2", "채택 경로와 공정 특허의 대조"),
        ("p", "patents"),
        ("p", "match"),
        ("p", "difference"),
        ("fig", "routes_literature"),
    ],
    # ── 3. 합성 조건 ──────────────────────────────────────────────────────
    "conditions": [
        ("p", "method"),
        ("table", "top3_s01"),
        ("table", "top3_s02"),
        ("p", "temperature_gap"),
        ("p", "parrot_fails"),
        ("table", "conditions_vs_patent"),
        ("fig", "conditions_vs_patent"),
        ("p", "verdict"),
    ],
    # ── 4. 산출율(수율) ────────────────────────────────────────────────────
    "yield": [
        ("p", "gate"),
        # 적용범위 밖 판정의 근거를 바로 뒤에 보인다. 절 끝에 두면 전용 모델 실험 문단
        # 뒤에 붙어, 읽는 사람이 그 문단을 받치는 그림으로 읽는다.
        ("fig", "amine_scope"),
        ("table", "yield_per_step"),
        ("p", "three_numbers"),
        ("table", "yield_models"),
        ("p", "specialist"),
        ("fig", "yield_models"),
    ],
    # ── 5. 합성 실험에 대한 결론 ───────────────────────────────────────────────
    "plan": [
        ("p", "intro"),
        ("table", "plan"),
        ("h2", "실험으로 확인해야 할 사항"),
        ("li", "catalyst"),
        ("li", "onepot"),
        ("li", "equiv"),
        ("li", "stepyield"),
        ("li", "synthex"),
    ],
    # ── 6. 모델의 성능과 한계 ─────────────────────────────────────────────────
    "limits": [
        ("p", "intro"),
        ("table", "failures"),
        ("h2", "경로 · 조건 예측의 한계"),
        ("p", "route_limits"),
        ("h2", "수율 예측의 한계"),
        ("p", "yield_limits"),
        ("h2", "보충 계산의 한계"),
        ("p", "calc_limits"),
        ("h2", "종합 판단"),
        ("p", "overall"),
        ("p", "no_generalize"),
    ],
    # ── 7. 사용한 모델과 설정 ─────────────────────────────────────────────────
    "models": [
        ("table", "models"),
        ("note", "run_record"),
    ],
    # ── 8. 추가 분석 ──────────────────────────────────────────────────────
    "extra": [
        ("h2", "8.1 결합 변화와 가능한 메커니즘"),
        ("fig", "step1_panel"),
        ("fig", "step2_panel"),
        ("p", "mech_charge"),
        ("p", "mech_caveat"),
        ("fig", "electron_sites"),
        ("p", "site_a"),
        ("p", "site_b"),
        ("p", "site_c"),
        ("h2", "8.2 궤도 계산"),
        ("p", "orbital_method"),
        ("fig", "frontier"),
        ("p", "orbital_caveat"),
        ("h2", "8.3 산도 (pKa) 분석"),
        ("p", "pka_thiol"),
        ("p", "pka_amine"),
        ("p", "pka_caveat"),
        ("h2", "8.4 입체 분석 — 두 번째 아릴화를 막는 것은 무엇인가"),
        ("p", "steric_method"),
        ("p", "steric_values"),
        ("fig", "steric_3d"),
        ("fig", "ds_cpk"),
        ("fig", "sasa"),
        ("p", "steric_verdict"),
        ("p", "steric_patent"),
        ("h2", "8.5 용매와 반응 물질의 상태 \u2014 EPI Suite"),
        ("p", "bp_method"),
        ("p", "bp_result"),
        ("table", "solvent_bp"),
        # 용매만 보면 "그 온도까지 올릴 수 있는가" 에서 끝난다. 그 온도에서 반응물과
        # 생성물이 녹아 있는지 굳어 있는지는 따로 봐야 한다.
        ("p", "state_substances"),
        ("table", "substance_state"),
        ("h2", "8.6 하네스를 바꾸면 무엇이 달라지는가"),
        ("p", "harness_method"),
        ("table", "harness"),
        ("p", "harness_finding"),
    ],
}


def paragraph_slots(section_id):
    """그 절에서 Solar 가 채워야 하는 문단 자리를 차례대로 돌려준다."""
    return [b for b in LAYOUT[section_id] if b[0] in ("p", "li")]


def expected_paragraphs(section_id):
    return len(paragraph_slots(section_id))


# ── 약물마다 달라지는 것은 여기 두지 않는다 ────────────────────────────────
# 특허번호·촉매 금속·반응 이름 같은 것은 그 약물의 답이지 절차가 아니다. 스킬에 박아 두면
# 다른 약물로 돌렸을 때 "WO 2013/102573 이 안 나왔다" 며 반려한다. 과제 안내 10.1 이
# 금지하는 것이 바로 그런 고정이다.
#
# 그래서 약물별 규칙은 근거 파일의 report_rules 에서 읽는다. 근거 파일은 그 약물의 실제
# 모델 출력에서 만들어지므로, 약물이 바뀌면 규칙도 같이 바뀐다.
#
#   report_rules.required_claims    절마다 반드시 담아야 할 판정
#   report_rules.forbidden_phrases  그 약물에서 틀린 것으로 판명된 말
#   report_rules.corrections        계산·문헌이 초안을 뒤집은 내용. 지침에 실어 보낸다
#
# 아래 _DEFERRAL 만 여기 남는다. 약물과 무관하게 "모델이 자기 일을 미룬다" 는 문제라서다.

# 모델이 자기가 못 한 일을 본문에 변명으로 적어 둔 적이 있다.
# "그림 11장은 ... 현재 텍스트 버전에서는 생략되었다" 가 그대로 제출될 뻔했다.
# 그림은 파이썬이 넣으므로 본문에 그 얘기가 나올 이유가 없다.
_DEFERRAL = [
    "삽입되어야",
    "텍스트 버전",
    "생략되었다",
    "나중에 삽입",
    "그림 삽입 예정",
    "추후 삽입",
]


def rules_from(evidence):
    """근거 파일에서 약물별 보고서 규칙을 읽는다. 없으면 빈 규칙으로 돈다."""
    r = (evidence or {}).get("report_rules") or {}
    return {
        "required_claims": r.get("required_claims") or {},
        "forbidden_phrases": _DEFERRAL + list(r.get("forbidden_phrases") or []),
        "corrections": list(r.get("corrections") or []),
    }


def briefs_from(evidence):
    """근거 파일에서 문단 자리별 지시문을 읽는다. 빠진 자리가 있으면 멈춘다."""
    got = (evidence or {}).get("layout_briefs") or {}
    missing = []
    for sid in SECTIONS:
        for kind, slot in paragraph_slots(sid):
            if not (got.get(sid) or {}).get(slot):
                missing.append("%s/%s" % (sid, slot))
    if missing:
        raise ValueError(
            "근거 파일에 문단 지시문이 없다: %s. 근거 생성기의 LAYOUT_BRIEFS 를 "
            "report_layout.LAYOUT 과 맞춘다." % ", ".join(missing[:8]))
    return got

ROOT = Path(__file__).resolve().parents[2]


def figure_path(info):
    """근거 파일의 그림 경로를 실제 파일로 바꾼다.

    상대 경로면 저장소 뿌리에 붙인다. 옛 근거 파일에는 절대 경로가 들어 있으므로 그것도
    받아 준다. 어느 쪽이든 없는 파일이면 바로 말하고 멈춘다. 그림을 못 찾은 채로 보고서를
    만들면 그림 없는 보고서가 나온다.
    """
    raw = (info or {}).get("file", "")
    if not raw:
        raise FileNotFoundError("그림 경로가 비어 있다: %r" % (info,))
    p = Path(raw)
    if not p.is_absolute():
        p = ROOT / p
    if not p.is_file():
        raise FileNotFoundError(
            "그림 파일이 없다: %s (근거 파일에는 %r 로 적혀 있다). 그림을 먼저 그린다." % (p, raw))
    return p
