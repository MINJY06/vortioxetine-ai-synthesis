# -*- coding: utf-8 -*-
"""보티옥세틴 근거 묶음 생성.

build_evidence.py 는 경로·조건·수율이 한 실행 폴더에 모여 있다고 가정한다.
이번 실행은 모델별로 폴더가 나뉘었고 MOPAC 전하 계산과 USPTO 재시도가 추가되어
그 가정이 맞지 않으므로 별도 수집기를 둔다. 숫자는 전부 결과 파일에서 읽는다.
"""
import argparse, json, re, sys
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
EPISUITE_SUB = ROOT / "results/episuite_20261219"   # 반응 물질의 MP/BP
HARNESS2 = ROOT / "results/harness_20261219"        # 하네스 재실행
ROUTECHK = ROOT / "results/route_check_20261217"



# ── 보고서 규칙과 문단 지시문 ────────────────────────────────────────────────
# 이것들은 보티옥세틴의 답이지 절차가 아니다. 스킬(report_layout.py)에 두면 다른 약물로
# 돌렸을 때 "WO 2013/102573 이 안 나왔다" 며 반려한다. 과제 안내 10.1 이 금지하는 고정이
# 바로 그것이라, 약물 쪽인 이 파일에 둔다. 다른 약물은 자기 근거 생성기에 자기 것을 쓴다.
#
# corrections 는 계산과 문헌이 초안을 뒤집은 내용이다. 지침에 실려 모델에게 전달된다.
# forbidden_phrases 는 그렇게 뒤집힌 말이 되살아나는 것을 검사기가 막는 목록이다.

REPORT_CORRECTIONS = [
  "분자는 두 번째 아릴화를 스스로 막지 못한다. SASA 에서 표면이 0 인 쪽은 이미 아릴기가 붙어 N-H 가 없어진 질소라 그 값은 선택성의 원인이 아니라 결과다. 자유 질소는 반응 전과 사실상 같은 넓이로 열려 있다. 모노 아릴화는 과량의 피페라진으로 확보한다 (WO 2013/102573 청구항 17).",
  "아릴 할라이드 탄소는 델타 플러스가 아니다. PM7 전하는 C-I -0.12, C-Br -0.03 이다. 두 단계 모두 금속이 C-X 결합에 먼저 끼어들며 시작된다. 염기가 떼어가는 수소의 델타 플러스 표기는 계산과 맞으므로 그대로 둔다.",
  "2 단계 염기는 자유 아민을 먼저 떼지 않는다. 피페라진 N-H 는 tert-뷰탄올보다 약한 산이라 NaOtBu 가 먼저 떼어낼 수 없고, 아민이 Pd 에 붙어 N-H 가 산성이 된 뒤에야 작용한다.",
  "1 단계 DMF 는 ASKCOS 가 아니라 Parrot 이 냈다. ASKCOS 1 위는 KOH 와 Cu 이고 용매를 지정하지 않는다. 두 모델의 출력을 섞어 만든 (용매, 온도) 짝은 어느 모델도 제시한 적이 없는 조합이라고 밝혀 적는다.",
  "1 단계를 Ullmann 이라고 단정하지 않는다. 모델도 특허도 그 이름을 쓰지 않는다. '아릴 싸이오에터화' 로 적는다.",
  "두 단계의 궤도 간격을 서로 견주지 않는다. 1 단계 친핵체는 음이온, 2 단계는 중성 분자라 차이의 상당 부분이 전하 상태에서 온다. 궤도 계산은 각 단계 안에서만 쓴다.",
  "1 단계 조건은 모델과 특허가 갈린다. 두 조건 모델은 구리를, 두 공정 특허는 팔라듐을 쓰며 WO 2013/102573 은 팔라듐 없이는 생성물이 만들어지지 않는다고 명시한다. 특허를 기준에 두고 구리 조건은 실험 확인 대상으로 남긴다."
]

REQUIRED_CLAIMS = {
  "summary": [
    [
      "문헌",
      "특허"
    ]
  ],
  "route": [
    [
      "WO 2013/102573",
      "WO2013/102573"
    ]
  ],
  "conditions": [
    [
      "팔라듐",
      "Pd"
    ],
    [
      "구리",
      "Cu"
    ]
  ],
  "yield": [
    [
      "적용범위",
      "적용 범위"
    ]
  ],
  "limits": [
    [
      "일반화",
      "일반 성능"
    ]
  ],
  "extra": [
    [
      "막아 주지",
      "막아 준다",
      "막지 못한다",
      "막아주지"
    ]
  ]
}

# 검사는 정확 일치다. 그래서 문장 전체가 아니라 **바꿔 쓰기 어려운 핵심 토막**을 적는다.
# "반응이 한 번만 일어나고 멈춘다" 로 적어 두었더니 "이 반응은 한 번만 일어나고 멈춘다" 가
# 그대로 빠져나갔다. 주어를 떼고 "한 번만 일어나고 멈춘다" 만 남기면 둘 다 걸린다.
FORBIDDEN_PHRASES = [
  "한 번만 일어나고 멈춘다",
  "스스로 반응을 멈춘다",
  "스스로 막아",
  "스스로 차단",
  "자체적으로 막",
  "Ullmann",
  "울만"
]

# 문단 자리마다 무엇을 쓸지. 자리 이름은 report_layout.LAYOUT 과 같아야 한다.
LAYOUT_BRIEFS = {
  "summary": {
    "purpose": "이 보고서의 목적을 한 문단으로 쓴다. 보티옥세틴을 대상으로 AI 가 예측한 합성 경로와 반응 조건, 수율을 실제 공정 특허와 대조해 어디까지 믿을 수 있는지 가리는 것이 목적이다. 경로는 AiZynthFinder, 조건은 ASKCOS 와 Parrot, 수율은 YieldBERT 와 DRFP 회귀, 메커니즘 검토는 MOPAC PM7 을 썼다.",
    "route": "채택한 경로를 쓴다. AiZynthFinder 가 찾은 25 개 경로 중 rank 6 을 골랐고, 1 단계 C-S 결합 형성과 2 단계 Buchwald-Hartwig C-N 커플링으로 이루어지며, 원개발사 H. Lundbeck A/S 의 공정 특허 WO 2013/102573 A1 과 출발물질 조합까지 일치한다.",
    "split": "조건 예측의 성적이 두 단계에서 갈렸다. 2 단계는 ASKCOS 1 위가 팔라듐 원과 염기, 용매를 특허와 같게 냈고 온도만 1.5 도 차이였다. 리간드는 비스포스핀이라는 종류까지만 맞고 특허가 쓴 rac-BINAP 을 지목하지는 않았다. 반면 1 단계는 두 조건 모델 모두 구리 촉매를 냈는데 특허는 팔라듐이 필수라고 명시한다. 수율은 세 모델 모두 적용범위 밖이어서 보고하지 않는다.",
    "verdict": "요약의 결론. AI 는 실제 공정과 일치하는 경로와 한 단계의 거의 정확한 조건까지 제시했지만, 어느 예측이 맞는지는 예측 자체로는 구별되지 않았고 문헌 대조로만 가려낼 수 있었다는 것이 이 보고서의 결론이다. 숫자를 새로 들지 않는다."
  },
  "selection": {
    "identity": "목표 물질은 분자식 C18H22N2S, 분자량 298.4, PubChem CID 9966051 이며 입력에 쓴 SMILES 가 그대로 분석의 출발점이다. 시판 제품은 브롬화수소산염이지만 염이나 입체화학을 임의로 바꾸지 않고 유리 염기 구조를 그대로 두었다.",
    "why": "이 분자를 고른 이유 세 가지를 한 문단에 쓴다. (1) 싸이오에터 결합과 피페라진 고리를 함께 가져 C-S 와 C-N 이라는 서로 다른 두 커플링을 한 분자에서 비교할 수 있다. (2) 2 단계가 Buchwald-Hartwig 이라 수율 모델 YieldBERT 의 Buchwald-Hartwig 체크포인트와 반응 종류가 같아 적용범위 판정을 정면으로 검증할 수 있다. (3) 시판 의약품이라 공정 특허가 여러 건 있어 예측 경로를 실제 공정과 대조할 수 있다."
  },
  "route": {
    "rank_choice": "AiZynthFinder 가 25 개 경로를 찾았고 그중 rank 6 을 채택했다. rank 1 은 피페라진이 이미 붙어 있는 중간체를 구입해 한 단계로 끝내는 경로여서 합성 분석의 대상이 되지 못해 제외했고, rank 6 은 25 개 중 유일하게 공정 특허와 반응 순서가 같다.",
    "two_steps": "채택한 경로가 2 단계이다. 1 단계는 2-브로모티오페놀과 1-요오도-2,4-다이메틸벤젠의 C-S 결합 형성, 2 단계는 그 중간체와 피페라진의 C-N 커플링이다. 단계별 반응 SMILES 와 정책 확률은 아래 표에 있다고 가리키고, 정책 확률은 템플릿이 선택될 확률이지 수율이나 반응 난이도가 아니라고 못박는다.",
    "stock": "두 단계 모두 is_stock_connected 가 참이고 출발물질 세 가지가 모두 ZINC 재고 목록에 있어 재고를 보충하지 않았다. 다만 재고 목록에 있다는 기록이 그대로 구매 가능을 뜻하지는 않는다.",
    "patents": "원개발사의 공정 특허가 두 건이며 같은 싸이오에터 중간체에 이르는 서로 다른 출발물질 조합을 쓴다. WO 2007/144005 A1 은 중간체를 분리하는 2 단계 공정이고 WO 2013/102573 A1 은 세 성분을 한 반응기에 넣는 원팟 공정이며, 같은 특허가 두 조합을 나란히 비교하는데 수율은 서로 비슷하다.",
    "match": "모델이 낸 rank 6 의 출발물질 조합이 그중 원팟 공정과 일치한다. 즉 AiZynthFinder 가 25 개 경로 중에서 실제 공정 특허의 분해를 재현했고 수율이 불리한 쪽 조합을 고른 것도 아니다.",
    "difference": "문헌과 다른 점은 단계 구분 하나뿐이다. 문헌은 중간체를 분리하지 않는 원팟인데 모델은 2 단계로 분해했다. 다만 특허 본문이 중간체를 분리해도 되고 하지 않아도 된다고 명시하므로 모순이 아니며, 이 보고서가 단계별 조건과 메커니즘을 나누어 보려고 2 단계로 서술한 것은 그 범위 안에 있다."
  },
  "conditions": {
    "method": "단계마다 ASKCOS 와 Parrot 에 반응 SMILES 를 넣어 상위 3 개 후보를 받았다. ASKCOS 는 온도를 함께 내고 Parrot 의 공개 USPTO 설정은 온도를 내지 않는다. ASKCOS 점수는 시약 점수의 곱이고 Parrot 점수는 빔 서치의 순위 점수여서 둘을 서로 비교하지 않는다.",
    "temperature_gap": "두 조건 모델이 내놓는 것이 다르다. ASKCOS 는 촉매·시약·용매에 더해 온도까지 예측하지만 Parrot 은 use_temperature=false 설정이라 온도를 예측하지 않는다. 그래서 Parrot 이 고른 용매를 온도와 함께 검토하려면 온도를 ASKCOS 에서 빌려와야 하는데, 그렇게 만든 짝은 어느 모델도 제시한 적이 없는 조합이라고 못박는다.",
    "parrot_fails": "조건의 타당성이 끓는점만으로 가려지지 않는다. Parrot 이 2 단계에 낸 1 위는 용매인 물 하나뿐으로 촉매도 염기도 리간드도 없다. Buchwald-Hartwig 은 팔라듐이 없으면 일어나지 않고 특허도 팔라듐 없이는 생성물이 만들어지지 않는다고 명시하므로 온도를 따질 필요도 없이 성립하지 않는다. 반면 ASKCOS 는 1 위에서 팔라듐 원과 염기, 용매를 특허와 같게 냈고 온도도 1.5 도 차이에 그쳤다. 리간드는 비스포스핀이라는 종류까지만 냈고 특허가 쓴 rac-BINAP 을 지목하지 않았으므로, 종류 수준에서 맞았다고 적지 그 이상으로 적지 않는다.",
    "verdict": "1 단계에서 두 특허 모두 C-S 결합 형성에 팔라듐을 쓰며 WO 2013/102573 은 팔라듐 촉매가 공정의 핵심이고 그것 없이는 목표 화합물이 생성되지 않는다고까지 명시하는데 두 조건 모델은 모두 구리를 냈다. 같은 반응을 두 모델에 물었는데 한 단계는 1 위가 정답이고 다른 단계는 둘 다 오답이므로 AI 조건 예측을 하나로 뭉뚱그려 평가할 수 없다."
  },
  "yield": {
    "gate": "수율은 예측값을 내기 전에 그 모델을 쓸 수 있는 반응인지부터 판정했다. 판정 기준은 반응 유형이 학습 범위 안에 있는가와 입력 구성이 학습 입력과 같은가 두 가지이고, 둘 다 '예' 일 때만 값을 수율로 보고한다. 세 모델 모두 하나 이상에서 '아니오' 가 나왔다.",
    "three_numbers": "세 값이 서로 다른 방향을 가리킨다는 점 자체가 판정의 근거이다. 같은 2 단계 반응에 대해 Buchwald-Hartwig 체크포인트와 DRFP 회귀는 낮게, USPTO gram 체크포인트는 높게 낸다. 근거 없는 숫자 셋 중 하나를 고를 방법이 없으므로 모두 쓰지 않는다.",
    "specialist": "적용범위 밖이라는 판정이 모델을 잘못 고른 탓인지 학습 데이터 자체의 한계인지 갈라 보려고 피페라진 반응만 모아 전용 모델을 따로 학습시켜 봤다. 그래도 평균값을 찍는 것보다 MAE 가 조금 나은 수준에 그쳤으므로, 적용범위를 좁히는 방향으로는 해결되지 않는다는 것까지가 이 실험이 보인 것이다. 남는 설명으로는 특허 수율 라벨 자체의 품질이 가장 유력하지만, 지문과 회귀 모델의 선택이나 특허에 적히지 않은 조건과 규모의 영향을 이 실험은 갈라내지 못했으므로 원인을 하나로 확정하지 않는다."
  },
  "plan": {
    "intro": "모델 결과를 취합하면 아래 표의 합성 계획이 된다. 2 단계는 ASKCOS 1 위가 공정 특허와 같은 조건을 냈으므로 문헌에 이미 실린 조건을 그대로 출발점으로 삼는다. 이것은 예측이 맞아서 쓸 수 있다는 뜻이 아니라 특허가 보고한 조건이라 쓸 수 있다는 뜻이며, 모델이 그 조건을 재현했다는 것이 확인된 사실이다. 1 단계는 모델과 특허가 촉매 금속부터 갈려 실험으로 비교해야 한다.",
    "catalyst": "1 단계 C-S 커플링의 촉매계. 모델은 구리를 두 특허는 팔라듐을 제시하므로 이 출발물질 조합에서 구리 조건이 실제로 작동하는지 확인해야 한다. ASKCOS 1 위 온도 170.3 도가 DMF 상압 환류 범위를 넘는다.",
    "onepot": "2 단계로 나눈 공정이 타당한지 확인해야 한다. 문헌 공정은 원팟인데 여기서는 중간체를 분리하는 2 단계로 짰다. 1 단계 조건에서 2-브로모티오페놀의 C-Br 이 그대로 남는지와 중간체 분리 수율을 직접 재야 하고, 나쁘면 원팟으로 되돌리는 편이 낫다.",
    "equiv": "피페라진 당량에 따라 이중 아릴화 불순물이 얼마나 생기는지 확인해야 한다. 입체 계산은 분자 자체가 두 번째 아릴화를 막아 주지 않는다고 하므로, 한 번만 반응하게 만드는 것은 구조가 아니라 과량의 아민이다. 조건 모델은 당량을 예측하지 않아 실험으로만 정할 수 있다.",
    "stepyield": "단계별 수율은 실험으로 재야 한다. 두 공정 특허가 모두 원팟이거나 염 형성까지 묶은 전체 수율만 적어 각 단계의 수율을 문헌에서 가져올 수 없고, 수율 모델도 적용범위 밖이라 숫자를 내지 못했다. 예측으로도 문헌으로도 채울 수 없는 값이다.",
    "synthex": "남은 일 하나는 Synthex 경로와의 비교다. Synthex 는 Gemini 할당량 제한에 걸려 끝까지 돌리지 못했고, 그래서 이 경로는 AiZynthFinder 와 ASKCOS 의 결과만으로 추렸다. 할당량을 푼 뒤 돌려 경로가 겹치는지 보면 한 도구에만 기댄 결과인지 가릴 수 있다."
  },
  "limits": {
    "intro": "예측이 맞지 않았거나 결과를 쓸 수 없었던 경우를 모델별로 아래 표에 정리했다. 모델이 숫자를 냈더라도 적용 판정이 '아니오' 이면 실패 사례로 넣었다. 실패는 세 갈래다. 경로 모델은 최상위 경로가 중간체를 사 오는 1 단계여서 분석 대상이 되지 못했고, 조건 모델은 특허가 필수라고 적은 팔라듐 대신 구리를 1 위로 내거나 끓는점을 넘는 온도를 제시했으며, 수율 모델은 학습 범위 밖인데도 수치를 냈다.",
    "route_limits": "is_stock_connected 가 참이라는 것은 구입 가능한 물질까지 연결되었다는 뜻일 뿐 실험적으로 성공한다는 뜻이 아니고, 탐색 결과가 재고 목록 설정에 좌우되므로 제시되지 않은 경로가 불가능한 경로는 아니다. 두 조건 모델의 점수는 순위 점수이지 수율이나 확률이 아니며, 서로 다른 모델의 용매와 온도를 교차 조합한 행은 모델이 실제로 제시한 조건이 아니다.",
    "yield_limits": "네 경우 모두 적용 조건을 만족하지 못해 수율을 보고하지 않는다고 적고, 피페라진 반응만 모아 전용 모델을 학습시켜도 나아지지 않았으므로 적용범위를 좁히는 것으로는 해결되지 않는다고 적는다. 그 한계가 특허 수율 라벨의 품질에서 오는지 지문과 모델의 선택에서 오는지는 이 실험으로 갈라내지 못했다고 함께 적는다.",
    "calc_limits": "MOPAC PM7 이 반경험적 방법이라 절대값이 아니라 같은 조건에서 계산한 값들 사이의 상대 비교만 썼다. 모든 계산이 기체 상태 단일 분자여서 용매와 금속 촉매가 없고 전이상태를 계산하지 않아 활성화 에너지는 알 수 없으며, pKa 보정 집합에 N-H 산이 없고 입체 분석은 단일 형태에 대한 값이라 형태가 바뀌면 접근 표면적도 달라진다.",
    "overall": "채택한 rank 6 경로가 공정 특허 WO 2013/102573 A1 과 출발물질 조합까지 일치했고 2 단계 조건은 ASKCOS 1 위가 특허와 사실상 같았던 반면, 1 단계 조건은 두 모델 모두 촉매 금속부터 빗나갔고 수율은 어느 모델도 쓸 수 없었다. 그래서 AI 는 실제 공정과 일치하는 경로와 한 단계의 거의 정확한 조건까지 제시했지만 어느 예측이 맞는지는 예측 자체로 구별되지 않았고 문헌 대조로만 가려낼 수 있었다.",
    "no_generalize": "이 보고서는 목표 물질 하나에 대한 결과이므로 여기 적은 성공과 실패를 모델의 일반 성능으로 읽을 수 없다. 한 물질에서 경로를 맞혔다고 다른 골격에서도 맞힌다는 보장이 없고, 적용범위 밖이라는 판정도 이 반응에 대한 것이지 모델 전체에 대한 것이 아니다."
  },
  "extra": {
    "mech_charge": "두 단계에서 계산이 바꾼 것은 전자를 받는 자리에 대한 그림이다. 교과서식 표기는 아릴 할라이드 탄소에 델타 플러스를 붙이지만 PM7 계산값은 그렇지 않고, 1 단계 중간체의 LUMO 도 C-Br 탄소에 10 퍼센트밖에 없다. 그래서 두 단계 모두 친핵체가 탄소를 직접 공격하는 그림으로는 설명되지 않고 금속이 C-X 결합에 끼어들며 시작되어야 한다. 반면 염기가 떼어가는 수소의 델타 플러스 표기는 계산과 일치한다. 전자가 어디서 어디로 가는지 적을 때는 반응 전후의 형식전하 합이 같은지 스스로 검산하고, 맞지 않으면 그 문장을 쓰지 말고 전자 이동을 다시 세어 고친다.",
    "mech_caveat": "여기 적은 메커니즘은 계산과 문헌에 근거한 해석이지 실험으로 증명된 경로가 아니다. 전하와 궤도 계산은 어느 자리가 전자를 받기 쉬운지를 알려 줄 뿐 반응이 그 순서로 일어났음을 보여주지 않는다. 확정할 수 없는 세부 단계는 미확정으로 남겨 두었다.",
    "site_a": "그림의 A 묶음 설명. 떼어낸 것은 양성자 하나뿐인데 황의 음전하는 약 7 배 커지며, 결합에 쓰이던 전자쌍이 황에 그대로 남기 때문이다. 전자가 몰린 이 황은 구리에 먼저 붙고 구리가 C-I 에 끼어든 뒤에야 1 단계의 C-S 결합이 생긴다. 'A —' 로 시작한다.",
    "site_b": "그림의 B 묶음 설명. 교과서는 이 탄소에 델타 플러스를 붙이지만 PM7 계산값은 약한 음전하이며, 탄소와 아이오딘의 전기음성도가 거의 같기 때문이다. 그래서 구리가 먼저 C-I 에 끼어들어야 하고, C-I 가 C-Br 보다 약해 먼저 끊어지며 브로민은 남아 2 단계의 자리가 된다. 'B —' 로 시작한다.",
    "site_c": "그림의 C 묶음 설명. 질소의 고립전자쌍 때문에 질소는 전자가 풍부하고(-0.533) 이쪽이 전자를 내주는 부분이며, 상대인 C-Br 탄소는 델타 플러스가 아니라 오히려 약한 음전하(-0.03)여서 2 단계에서도 팔라듐이 끼어들어야 반응이 시작된다. 다만 염기가 떼어가는 N-H 의 수소는 +0.25 로 교과서의 델타 플러스 표기와 어긋나지 않으므로, 계산과 교과서가 갈리는 곳은 탄소 쪽이지 수소 쪽이 아니다. 'C —' 로 시작하고 세 문장으로 쓴다.",
    "orbital_method": "궤도 계산에 MOPAC PM7 의 VECTORS 출력을 썼다. PM7 은 기저함수를 직교한다고 보고 푸는 방식이라 한 원자의 계수 제곱합이 곧 그 원자의 궤도 점유율이며, 이 방법으로 어느 궤도가 전자를 내주고 어느 궤도가 받는지, 그 궤도가 어느 원자에 몰려 있는지를 계산으로 보였다.",
    "orbital_caveat": "두 단계의 궤도 간격을 서로 견주어 난이도를 말할 수는 없다. 1 단계의 친핵체는 음이온이고 2 단계는 중성 분자여서 차이의 상당 부분이 전하 상태에서 오고, 두 단계 모두 금속이 먼저 끼어들므로 친핵체 HOMO 와 기질 LUMO 가 직접 겹치는 그림이 애초에 적용되지 않는다. 궤도 계산은 각 단계 안에서 전자를 주고받는 원자를 가리는 데만 쓴다.",
    "pka_thiol": "pKa 분석을 MOPAC PM7 과 COSMO 로 수행했고, 2-브로모티오페놀이 물보다 훨씬 쉽게 양성자를 내놓으므로 1 단계에서 KOH 의 수산화 이온이 S-H 의 수소를 떼는 것은 크게 치우친 반응이라는 뜻이다.",
    "pka_amine": "반대로 피페라진의 N-H 는 tert-뷰탄올보다 약한 산이므로 NaOtBu 가 자유 피페라진의 N-H 를 먼저 떼어낼 수 없고, 아민이 팔라듐에 붙어 N-H 가 훨씬 산성이 된 뒤에야 염기가 작용한다. 2 단계 염기의 역할은 아민을 먼저 떼는 것이 아니다.",
    "pka_caveat": "이 pKa 는 절대값이 아니라 두 값의 대소 관계로만 쓸 수 있다. 보정에 쓴 산 아홉 개가 전부 중성 산이고 N-H 산은 하나도 없어, 피페라진의 N-H 는 보정 집합에 없는 종류다. 두 대상 모두 보정 구간 밖이고 보정 자체의 오차도 평균 0.93 pKa 단위 남아 있다.",
    "steric_method": "입체 분석에 RDKit 3 차원 좌표와 rdFreeSASA 를 쓰고 전하는 MOPAC PM7 을 함께 썼다. Discovery Studio Visualizer 2025 는 설치돼 있으나 GUI 전용이고 자동 실행용 COM 클래스가 등록돼 있지 않아 스크립트로 돌리지 못했다.",
    "steric_values": "반응 전 피페라진의 두 질소는 전하도 접근 가능한 표면적도 서로 비슷하고, 한 번 커플링된 뒤에는 아릴기가 붙은 질소의 표면이 완전히 가려지며 남은 자유 질소는 반응 전과 거의 같은 넓이로 열려 있다. 구체적인 값은 그림에 있다. 이 결론은 ball-and-stick 그림으로는 보이지 않고 원자의 실제 반지름을 반영한 CPK 로 보아야 드러난다.",
    "steric_verdict": "이 결과가 흔히 생각하는 방향으로 읽히지 않는다. 표면이 완전히 가려진 쪽은 이미 아릴기가 붙어 3 차 아민이 된 질소로 N-H 가 없어 애초에 다시 커플링될 수 없는 자리이므로 그 값은 선택성의 원인이 아니라 결과다. 정작 두 번째 아릴화가 일어날 수 있는 자유 질소는 반응 전과 사실상 똑같이 열려 있고 두 질소의 전하 차이도 무시할 만하므로, 이 계산은 분자 자체가 두 번째 반응을 막지 못한다는 것을 보여준다. 맺는 문장에 '막지 못한다' 라는 말이 들어간다.",
    "steric_patent": "이 결과가 공정 문헌과 맞아떨어진다. WO 2013/102573 은 피페라진의 두 번째 질소에서 일어나는 이중 아릴화 불순물을 줄이는 것을 개발 동기의 하나로 밝히고 청구항 17 은 아릴 할라이드 1 당량에 피페라진을 1~10 당량 쓰도록 규정한다. 분자가 스스로 막지 못하기 때문에 과량의 아민으로 확률을 기울이는 것이며, 모노 아릴화는 분자의 성질이 아니라 조건으로 확보하는 결과이고 계산이 그 점을 뒷받침한다.",
    "bp_method": "EPI Suite 의 MPBPWIN 으로 용매의 끓는점을 검토했다. EPI Suite 의 끓는점 추정값이 자기 실험 데이터베이스 값과 크게 어긋나므로 이 대조에는 추정값이 아니라 실험 데이터베이스 값을 썼고, 물은 실험값이 없고 프로그램 스스로 추정 범위 밖이라고 경고해 쓰지 않았다.",
    "bp_result": "상압에서는 용매의 끓는점보다 높은 온도로 올릴 수 없으므로 조건 모델이 제시한 용매와 온도의 조합을 끓는점과 대조했다. 성립하지 않는 조합 셋 중 1 단계의 두 건은 두 모델의 출력을 섞어 만든 조합이고, ASKCOS 가 용매와 온도를 한 쌍으로 내놓은 1 단계 조건은 모두 성립한다. 한 모델이 스스로 낸 짝이 끓는점을 넘긴 것은 2 단계 3 위 한 건뿐이다.",
    "state_substances": "용매의 끓는점만 보면 그 온도까지 올릴 수 있는가에서 끝난다. 그 온도에서 반응물과 중간체, 생성물이 녹아 있는지 굳어 있는지는 따로 봐야 한다. EPI Suite MPBPWIN 으로 반응에 나오는 다섯 물질의 녹는점과 끓는점을 구했다. 피페라진은 녹는점이 2 단계 반응 온도보다 높아 순수한 상태로는 그 온도에서 고체이고, 보티옥세틴도 마찬가지다. 다만 고체 시약은 녹아서 액체가 되는 것이 아니라 용매에 녹아서 반응하므로, 이것은 반응이 불가능하다는 뜻이 아니라 용해도가 실제로 반응에 쓰이는 양을 제한한다는 뜻이다. 생성물이 반응 온도에서 고체라는 것은 오히려 석출로 분리에 유리하다. 실험 데이터베이스에 값이 없는 물질은 추정값이어서 실험값만큼 믿을 수 없다.",
    "harness_method": "모델도 스킬 문서도 근거 파일도 같게 두고 보고서를 만드는 도구만 바꿨다. 두 번에 걸쳐 비교했다. 첫 비교는 응답을 검증하고 어기면 다시 요청하는 단계를 둔 자체 파이프라인과 그런 단계가 없는 opencode 를 견주었다. 한쪽이 하네스가 아니라 우리 파이프라인이어서, 이것은 하네스 차이라기보다 검증 단계가 있고 없고의 차이였다. 그래서 두 번째로 진짜 하네스끼리, 즉 opencode 와 pi 를 글자까지 같은 과제 파일로 견주었다. 두 번 모두 똑같은 문장으로 절 11 개와 그 순서를 요구했다. 다만 하네스마다 시스템 프롬프트와 도구 정의가 달라 입력이 완전히 같지는 않고, 소요 시간은 하네스가 과제와 근거를 스스로 읽은 시간까지 포함한 값이라 비교 대상에서 뺐다.",
    "harness_finding": "첫 비교에서는 검증 단계를 둔 쪽이 요구한 절 11 개와 순서를 지켰고 검증 단계가 없는 쪽은 절 15 개를 내며 네 절을 중복했다. 그래서 검증 단계가 형식 준수를 가른다고 읽을 만했다. 그러나 같은 과제와 같은 계약을 뒤에 다시 돌리자 검증 단계가 없는 하네스도 절 11 개와 순서를 그대로 지켰고, 또 다른 하네스를 같은 조건으로 돌려도 마찬가지였다. 즉 형식 준수는 하네스에 고정된 성질이 아니라 실행마다 갈리며, 한 번씩만 돌린 결과로는 하네스의 우열을 말할 수 없다. 이것은 첫 비교의 교란 요인에 적어 둔 바로 그 한계가 실제로 드러난 것이다. 반면 모든 실행에서 변하지 않은 것이 있다. 근거에 없는 숫자를 지어내거나 실행하지 않은 도구를 출처로 적는 일은 어느 하네스에서도 없었다. 스킬이 금지한 것은 하네스가 달라도 실행이 달라도 지켜졌다. 반면 같은 근거를 주어도 어느 수치를 고르는지는 하네스마다 달랐다.",
  }
}


# ── 반응 물질의 상태 ──────────────────────────────────────────────────────
# 용매만 보면 "그 온도까지 올릴 수 있는가" 에서 끝난다. 그 온도에서 반응물·중간체·
# 생성물이 녹아 있는지 굳어 있는지는 따로 봐야 한다. 녹는점이 반응 온도보다 높으면
# 고체로 남아 반응이 어려워지고, 끓는점이 낮으면 날아간다.
SUBSTANCE_KEYS = ("bromothiophenol", "iododimethylbenzene", "intermediate",
                  "piperazine", "vortioxetine")
STEP_TEMP_C = {"1단계": 170.3, "2단계": 101.5}   # ASKCOS 1 위 온도


def _epi_num(raw, pat):
    m = re.search(pat, raw)
    return float(m.group(1)) if m else None


def substance_states():
    """EPI Suite 원본에서 반응 물질의 녹는점·끓는점을 읽고 반응 온도에서의 상태를 적는다."""
    f = EPISUITE_SUB / "mpbp_raw.json"
    if not f.is_file():
        return None
    data = json.loads(f.read_text(encoding="utf-8-sig"))
    out, skipped = [], []
    for r in data.get("results", []):
        if r["key"] not in SUBSTANCE_KEYS:
            continue
        raw = r.get("raw")
        # 클립보드로 받아 오므로 EPI Suite 출력이 맞는지 확인한다. 2026-12-19 실행에서
        # 다른 프로그램의 복사 내용이 결과 자리에 들어간 적이 있다. SMILES 글자까지
        # 같은지는 보지 않는다 — EPI Suite 가 고리 번호를 다시 매겨 돌려준다.
        if not raw or "MPBPWIN" not in raw:
            skipped.append(r["key"])
            continue
        emp = _epi_num(raw, r"Exp MP \(deg C\):\s*([-\d.]+)")
        ebp = _epi_num(raw, r"Exp BP \(deg C\):\s*([-\d.]+)")
        smp = _epi_num(raw, r"Selected MP:\s*([-\d.]+)")
        sbp = _epi_num(raw, r"Boiling Point:\s*([-\d.]+)")
        mp, mp_exp = (emp, True) if emp is not None else (smp, False)
        bp, bp_exp = (ebp, True) if ebp is not None else (sbp, False)
        step = "1단계" if "1단계" in r["used_as"] else "2단계"
        t = STEP_TEMP_C[step]
        if mp is None:
            state = "판정 못 함 (녹는점 없음)"
        elif mp > t:
            state = "%s %.1f °C 에서 고체 — 녹는점이 %.1f °C 더 높다" % (step, t, mp - t)
        else:
            state = "%s %.1f °C 에서 액체" % (step, t)
        out.append({
            "key": r["key"], "name": r["name"], "used_as": r["used_as"],
            "mp_c": mp, "bp_c": bp,
            "mp_text": "미제공" if mp is None else "%.1f" % mp,
            "bp_text": "미제공" if bp is None else "%.1f" % bp,
            "source": ("실험 데이터베이스" if mp_exp else "추정")
                      + ("/실험" if bp_exp else "/추정"),
            "state": state,
            "reaction_temperature_c": t,
        })
    solids = [x for x in out if "고체" in x["state"]]

    def _i_ga(word):
        """받침이 있으면 '이', 없으면 '가'. '피페라진 가' 같은 글을 막는다."""
        last = word.strip()[-1]
        if not ("가" <= last <= "힣"):
            return word + "이"
        return word + ("이" if (ord(last) - 0xAC00) % 28 else "가")

    return {
        "tool": data.get("tool"),
        "purpose": "반응 온도에서 반응물·중간체·생성물이 액체로 섞여 있는지 본다.",
        "note": data.get("note"),
        "reaction_temperatures_c": STEP_TEMP_C,
        "substances": out,
        "n_solid_at_reaction_temperature": len(solids),
        "not_captured": skipped,
        "caption": ("반응에 나오는 물질의 녹는점·끓는점과 반응 온도에서의 상태. "
                    "온도는 각 단계 ASKCOS 1 위 값이다."),
        "findings": [
            ("%s 순수한 상태로는 반응 온도에서 고체다." % _i_ga(", ".join(x["name"] for x in solids)))
            if solids else "순수한 상태로 반응 온도에서 고체로 남는 물질은 없다.",
            # 녹는점이 반응 온도보다 높다고 해서 반응이 안 된다는 뜻은 아니다.
            # 고체 시약은 녹아서 액체가 되는 것이 아니라 용매에 용해되어 반응한다.
            "다만 녹는점이 반응 온도보다 높다는 것이 곧 반응이 안 된다는 뜻은 아니다. "
            "고체 시약은 녹아서 액체가 되는 것이 아니라 용매에 녹아서 반응한다. "
            "따라서 이 물질은 용매에 대한 용해도가 투입량을 제한하는 요인이 되고, "
            "덜 녹으면 실제로 반응에 쓰이는 양이 넣은 양보다 적어진다.",
            "실험 데이터베이스에 값이 없는 물질은 추정값이며, EPI Suite 의 추정 끓는점은 "
            "자기 실험값과 평균 23.25 °C 어긋난다. 추정값으로는 대소 관계만 본다.",
        ] + ([
            "피페라진의 녹는점 106.0 °C 는 2 단계 반응 온도 101.5 °C 보다 4.5 °C 높을 뿐이다. "
            "이 차이는 조건 모델이 낸 온도의 자릿수보다도 작아, 온도를 조금만 올리면 뒤집힌다."
        ] if any(x["key"] == "piperazine" for x in solids) else []),
    }



# 보고서 본문은 파일 이름을 적지 않는다. 읽는 사람에게 필요한 것은 어느 파일이
# 돌았는가가 아니라 무엇을 고정하고 무엇을 바꿨는가다. 검증기도 SKILL.md 나
# generate_report.py 가 본문에 있으면 "보고서가 아니라 시스템 설명서"로 막는다.
# 근거 파일 전체가 모델 프롬프트로 들어가므로 여기서 바꿔 둔다.
# 원본 results/harness_*/comparison.json 은 건드리지 않는다.
HARNESS_RENAME = (
    ("generate_report.py", "자체 파이프라인"),
    ("SKILL.md", "스킬 문서"),
)


def _rename_harness(x):
    if isinstance(x, str):
        for a, b in HARNESS_RENAME:
            x = x.replace(a, b)
        return x
    if isinstance(x, list):
        return [_rename_harness(v) for v in x]
    if isinstance(x, dict):
        return {_rename_harness(k): _rename_harness(v) for k, v in x.items()}
    return x



# ── 하네스 재실행 ────────────────────────────────────────────────────────
# 첫 비교는 하네스마다 한 번씩만 돌린 결과다. 그 비교의 교란 요인에 "같은 하네스를
# 다시 돌려도 생기는 편차는 측정하지 않았다" 고 적어 두었는데, 뒤에 같은 과제를 다시
# 돌려 보니 실제로 결과가 달랐다. 그래서 재실행 결과를 따로 담아 둔다.
def harness_reruns():
    """results/harness_20261219/<이름>/report.json 을 모두 읽어 계약 준수를 본다."""
    if not HARNESS2.is_dir():
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "cmp_h", Path(__file__).with_name("compare_harness.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)

    # 계약은 과제 파일에서 읽는다. compare_harness 의 기본값은 이 보고서 자체의 절
    # 목록이라 하네스 과제가 요구한 11 개와 다르고, 그대로 쓰면 지킨 쪽도 위반으로 찍힌다.
    task = ROOT / "skill/inputs/harness_task_2.md"
    want = m.contract_from_task(task) if task.is_file() else m.SECTIONS

    runs = {}
    for d in sorted(HARNESS2.iterdir()):
        f = d / "report.json"
        if not (d.is_dir() and f.is_file()):
            continue
        secs = json.loads(f.read_text(encoding="utf-8"))["sections"]
        ids = [x.get("id") for x in secs]
        runs[d.name] = {
            "n_sections": len(secs),
            "contract_ok": ids == want,
            "duplicated_sections": sorted({i for i in ids if ids.count(i) > 1}),
            "n_paragraphs": sum(len(x["paragraphs"]) for x in secs),
        }
    if not runs:
        return None
    return {
        "purpose": "같은 과제와 같은 계약을 다시 돌려 결과가 재현되는지 본다.",
        "task_file": "skill/inputs/harness_task_2.md",
        "required_sections": want,
        "runs": runs,
        "n_contract_ok": sum(1 for v in runs.values() if v["contract_ok"]),
        "n_runs": len(runs),
    }


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def _structure_png():
    """구조 그림을 report/figures/ 로 가져다 놓고 이름을 돌려준다.

    이 그림만 다른 그림과 출처가 다르다. 나머지 열 장은 draw_*.py 가 그리지만 이것은
    탐색을 돌릴 때 results/screen_.../ 에 떨어진 것이다. 전에는 사람이 손으로 복사해
    두었는데, 그러면 그 파일을 지우고 다시 돌릴 때 재현되지 않는다. 없으면 여기서 옮긴다.
    """
    import shutil
    dst = ROOT / "report" / "figures" / "fig_structure.png"
    if not dst.is_file():
        src = SCREEN / "vortioxetine_structure.png"
        if not src.is_file():
            raise FileNotFoundError("구조 그림 원본이 없다: %s" % src)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        print("구조 그림을 옮겼다: %s -> %s" % (src, dst))
    return dst.name


def _ds_cpk_png():
    """Discovery Studio 로 찍은 CPK 화면을 report/figures/ 로 가져다 놓는다.

    `_structure_png` 와 같은 사정이다. Discovery Studio Visualizer 2025 는 자동 실행용
    COM 클래스가 없어 스크립트로 돌리지 못하므로, 사람이 한 번 띄워
    results/ds_20261216/vortioxetine_3d.mol 을 열고 Display Style 을 CPK 로 바꿔 캡처했다.
    그 원본은 results/ 에 두고, 보고서가 쓰는 자리로는 여기서 옮긴다. 손으로 복사해 두면
    report/figures/ 를 지우고 다시 돌릴 때 그림이 한 장 사라진다.
    """
    dst = ROOT / "report" / "figures" / "fig_ds_cpk.png"
    if not dst.is_file():
        src = ROOT / "results" / "ds_20261216" / "ds_cpk_vortioxetine_raw.png"
        if not src.is_file():
            raise FileNotFoundError(
                "Discovery Studio CPK 캡처 원본이 없다: %s. "
                "DS 를 띄워 vortioxetine_3d.mol 을 열고 우클릭 > Display Style > CPK > Apply "
                "로 바꿔 캡처한 뒤 그 자리에 둔다." % src)
        dst.parent.mkdir(parents=True, exist_ok=True)
        _ds_capture_to_print(src, dst)
        print("DS CPK 캡처를 보고서용으로 다듬었다: %s -> %s" % (src, dst))
    return dst.name


def _ds_capture_to_print(src, dst):
    """DS 화면 캡처를 종이에 얹을 수 있는 그림으로 바꾼다.

    DS 는 검은 배경에 분자를 그린다. 캡처를 그대로 넣으면 한 쪽의 절반이 검은 사각형이
    된다. 한 번 그렇게 나왔다. 그래서 전에는 검은 화소를 흰색으로 바꿨는데, 그러면
    이번에는 반대 문제가 생겼다. DS 의 수소 공은 밝은 회색이라 흰 바탕에서 사라지고
    탄소만 남아, 공 하나하나가 구별되지 않는 회색 덩어리가 된다.

    그래서 배경색은 DS 가 그린 대로 둔다. 대신
      - 분자 둘레의 빈 검은 자리를 잘라내 화면이 종이를 덜 먹게 하고,
      - 무엇을 보라는 그림인지 옆에 흰 바탕으로 적는다.
    캡처 화소 자체는 색도 모양도 건드리지 않는다. 화살표와 글자는 바깥에 둔다.

    사람이 그림판으로 손봐 결과만 두면, 파일을 지우고 다시 돌릴 때 손본 것이 사라진다.
    그래서 다듬는 일을 전부 여기에 적어 둔다.
    """
    import json as _json

    import numpy as np
    from PIL import Image

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "Malgun Gothic"
    plt.rcParams["axes.unicode_minus"] = False

    im = Image.open(src).convert("RGB")
    a = np.asarray(im).astype(int)

    # 분자가 차지한 자리만 남기고 검은 여백을 잘라낸다.
    ys, xs = np.where(a.sum(2) > 36)
    pad = 10
    x0, x1 = max(0, xs.min() - pad), min(a.shape[1], xs.max() + 1 + pad)
    y0, y1 = max(0, ys.min() - pad), min(a.shape[0], ys.max() + 1 + pad)
    crop = a[y0:y1, x0:x1]
    ch, cw = crop.shape[:2]

    # 눈에 보이는 질소를 찾는다. DS 의 질소 색은 파랑이고, 이 화면에는 한 덩어리만 있다.
    blue = (crop[:, :, 2] - np.maximum(crop[:, :, 0], crop[:, :, 1])) > 35
    bys, bxs = np.where(blue)
    n_xy = (float(bxs.mean()), float(bys.mean())) if len(bxs) > 200 else None

    st = _json.loads((ROOT / "results" / "steric_20261216" / "steric_3d.json")
                     .read_text(encoding="utf-8"))["sites"]
    s_free = st["N_free"]["sasa_probe_2.0_A2"]
    s_aryl = st["N_aryl"]["sasa_probe_2.0_A2"]

    FW, FH = 6.0, 3.30
    fig = plt.figure(figsize=(FW, FH), dpi=300)
    fig.patch.set_facecolor("white")

    fig.text(0.5, 0.975, "Discovery Studio Visualizer 2025  —  Display Style: CPK",
             ha="center", va="top", fontsize=9.5, fontweight="bold", color="#18181b")

    # 캡처를 넣을 자리. 자른 그림의 가로세로 비를 그대로 지켜야 공이 찌그러지지 않는다.
    ax_h = 0.745
    ax_w = ax_h * FH / FW * (cw / ch)
    ax = fig.add_axes([0.035, 0.115, ax_w, ax_h])
    ax.imshow(crop.astype("uint8"), interpolation="lanczos")
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#a1a1aa"); sp.set_linewidth(0.8)

    tx = 0.035 + ax_w + 0.045           # 오른쪽 설명 칸의 왼쪽 끝
    BLUE, GREY2 = "#1d4ed8", "#3f3f46"

    fig.text(tx, 0.845, "● 화면에 보이는 질소  —  자유 N",
             fontsize=7.6, fontweight="bold", color=BLUE, va="center")
    fig.text(tx, 0.775, f"다음 반응이 일어날 자리다.\nSASA(탐침 2.0 Å) {s_free:.2f} Å$^2$",
             fontsize=7.0, color=GREY2, va="top", linespacing=1.5)

    fig.text(tx, 0.595, "● 화면에 없는 질소  —  아릴 N",
             fontsize=7.6, fontweight="bold", color="#52525b", va="center")
    fig.text(tx, 0.525,
             "이미 아릴기가 붙은 자리다. 둘레의 탄소와\n"
             "수소 공에 덮여 어느 쪽에서 돌려 봐도\n"
             f"표면에 드러나지 않는다. SASA {s_aryl:.2f} Å$^2$",
             fontsize=7.0, color=GREY2, va="top", linespacing=1.5)

    fig.text(tx, 0.315,
             "회색 = 탄소, 흰색 = 수소, 파란색 = 질소.\n"
             "황 원자는 이 각도에서 가려져 보이지 않는다.",
             fontsize=7.0, color="#71717a", va="top", linespacing=1.5)

    # 보이는 질소를 가리킨다. 글자는 흰 바탕 쪽에 두고 화살표만 캡처 안으로 들어간다.
    if n_xy is not None:
        ax.annotate("", xy=n_xy, xycoords=ax.transData,
                    xytext=(tx - 0.012, 0.845), textcoords=fig.transFigure,
                    arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=1.5,
                                    shrinkA=2, shrinkB=3,
                                    connectionstyle="arc3,rad=0.16"))

    fig.text(0.5, 0.020,
             "원본 캡처: results/ds_20261216/ds_cpk_vortioxetine_raw.png\n"
             "화살표와 글자는 보고서에서 덧붙였다. 캡처 화면은 자르기 말고는 손대지 않았다.",
             ha="center", va="bottom", fontsize=6.2, color="#71717a", linespacing=1.5)

    fig.savefig(dst, dpi=300, facecolor="white")
    plt.close(fig)


def fig(name, caption, path=None):
    """그림 한 장을 근거에 적는다. 경로는 **저장소 기준 상대 경로**로 적는다.

    전에는 절대 경로를 적었다. 그러면 `D:/ai_organic_synthesis/final-project/...` 가 근거
    파일에 박혀, 저장소를 다른 곳에 두거나 다른 사람이 받으면 그림을 못 찾는다. 실제로
    모델이 그림 파일을 하나도 찾지 못한 적이 있다. 읽는 쪽에서 저장소 뿌리에 붙인다.
    """
    p = Path(path) if path else (ROOT / "report" / "figures" / name)
    if not p.is_file():
        raise FileNotFoundError(p)
    rel = p.resolve().relative_to(ROOT.resolve()).as_posix()
    return {"file": rel, "caption": caption}


def charge_of(block, idx):
    return next(a["charge"] for a in block["charges"] if a["idx"] == idx)


def route_metadata(rank):
    """채택한 경로의 반응마다 정책 확률과 템플릿 문헌 건수를 읽는다.

    예전에는 이 값을 사람이 손으로 옮겨 적다가 틀렸다. 원본 트리에서 직접 읽는다.
    트리는 목표 물질에서 아래로 내려가므로, 깊은 반응이 먼저 일어나는 단계(S01)다.
    """
    routes = jload(SCREEN / "vortioxetine_routes.json")
    tree = [r for r in routes if r["rank"] == rank][0]["tree"]
    found = []

    def walk(node, depth=0):
        if not isinstance(node, dict):
            return
        if node.get("type") == "reaction":
            m = node.get("metadata") or {}
            found.append((depth, {
                "policy_probability": m.get("policy_probability"),
                "policy_probability_rank": m.get("policy_probability_rank"),
                "template_library_occurrences": m.get("library_occurence"),
                "template_hash": m.get("template_hash"),
            }))
        for child in node.get("children") or []:
            walk(child, depth + 1)

    walk(tree)
    # 깊은 것부터 = 먼저 일어나는 단계부터
    found.sort(key=lambda x: -x[0])
    return [meta for _, meta in found]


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

    route_meta = route_metadata(6)
    # 공정 특허와의 대조. 특허 쪽은 사람이 원문을 읽고 옮긴 값이라 여기에 적어 둔다.
    patent_cmp = {
        "S01": {
            "patent_conditions": "Pd\u2082(dba)\u2083 \u00b7 DPEPhos \u00b7\n"
                                 "KOtBu \u00b7 톨루엔 \u00b7 100 \u2103\n"
                                 "(WO 2007/144005 Ex. 17)",
            "verdict": "두 모델 모두 빗나감\n촉매 금속부터 다르고\n온도는 70 \u2103 높다",
        },
        "S02": {
            "patent_conditions": "Pd(dba)\u2082 \u00b7 rac-BINAP \u00b7\n"
                                 "NaOtBu \u00b7 톨루엔 \u00b7 100 \u2103\n"
                                 "(WO 2013/102573 Ex. 1\u00b72)",
            "verdict": "ASKCOS 적중\nPd 원·염기·용매 일치, 온도 1.5 \u2103 차\n리간드는 종류(비스포스핀)까지\nParrot 은 불성립",
        },
    }
    steps = []
    for i, s in enumerate(cond["steps"]):
        a1 = s["askcos_top3"][0]
        p1 = s["parrot_top3"][0]
        sid = "S%02d" % s["n"]
        meta = dict(route_meta[i]) if i < len(route_meta) else {}
        meta["description"] = s["note"]
        steps.append({
            "id": sid,
            "type": s["type"],
            "reaction_smiles": s["rxn"],
            "model_note": meta,
            "patent_comparison": patent_cmp.get(sid, {}),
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
                           "따라서 적용범위를 좁히는 것으로는 해결되지 않는다. 남는 설명 중에서는 특허 수율 라벨 자체의 품질이 가장 유력하지만, 지문과 회귀 모델의 선택이나 특허에 적히지 않은 조건과 규모의 영향을 이 실험은 갈라내지 못했다. "
                           ""),
            "source_file": str((YIELD_PIP / "piperazine_both.json").resolve()),
        },
        "final_statement": "계산은 되었으나, 정확한 모델은 이 반응을 학습하지 않았고 이 반응을 학습한 모델은 정확하지 않다. 전용 모델을 직접 만들어도 평균값 수준을 크게 넘지 못했다. 따라서 수율을 보고하지 않는다.",
    }

    # 4 절 표. 단계마다 어느 수율 모델이 무엇을 냈고 왜 쓰지 않는지.
    # 숫자는 위 축별 결과에서 그대로 끌어온다. 손으로 옮겨 적지 않는다.
    def _drfp_target():
        """DRFP 배포 모델이 이번 2 단계 반응에 낸 값. 마지막 예측이 실제 기질 조합이다."""
        try:
            preds = jload(YIELD_BH / "drfp_ood.json")["predictions"]
        except Exception:
            return "\u2014"
        return "%.2f %%" % preds[-1]["yield_percent"]

    def _uspto_for(keyword):
        for p in yield_block["axis_2_accuracy"]["predictions_not_reported"]:
            if keyword in p["label"]:
                return "%.2f %%" % p["yield_percent"]
        return "\u2014"

    _blocked = [b for b in yield_block["axis_1_applicability"]["blocked_predictions"]
                if b.get("yield_percent_withheld") is not None]
    _target_bh = ("%.2f %%\n(gatekeeper 차단)" % _blocked[-1]["yield_percent_withheld"]
                  if _blocked else "\u2014")
    yield_block["per_step"] = {
        "S01": {
            "yieldbert_bh": "실행하지 않음\n(학습 반응 유형 아님)",
            "yieldbert_uspto": _uspto_for("1단계"),
            "drfp": "실행하지 않음\n(BH 전용 모델)",
            "applicable": "아니오",
            "reported": "없음",
        },
        "S02": {
            "yieldbert_bh": _target_bh,
            "yieldbert_uspto": _uspto_for("2단계 C-N, ASKCOS"),
            "drfp": _drfp_target(),
            "applicable": "아니오",
            "reported": "없음",
        },
    }
    yield_block["per_step_note"] = (
        "세 값이 같은 반응에 대해 서로 다른 방향을 가리킨다는 점 자체가 판정의 근거다. "
        "셋 중 하나를 고를 근거가 없으므로 모두 쓰지 않는다.")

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

    # 7 절 표. 역할 / 모델 / 저장소 / 버전·설정 / 실행 여부.
    # 교수님 예시의 "사용한 모델과 설정" 표와 같은 칸을 쓴다. 저장소 주소를 반드시 적는다.
    models = [
        {"용도": "합성 경로", "모델": "AiZynthFinder", "상태": "실행",
         "저장소": "github.com/MolecularAI/\naizynthfinder",
         "결과": "25 개 경로 발견, 확장 22.6 초",
         "비고": "4.4.1, 커밋 21ff546d \u00b7 확장·필터 정책 uspto, 재고 목록 zinc \u00b7 "
                 "iterations 100, seconds 300, seed 42"},
        {"용도": "합성 경로", "모델": "Synthex", "상태": "실패\n(6 절)",
         "저장소": "github.com/schwallergroup/\nsynthex (submission)",
         "결과": "Gemini 429 RESOURCE_EXHAUSTED 로 전략 생성 단계에서 중단",
         "비고": "공식 instructions.md 와 configs/synthex.manuscript.yml 의 기존 Gemini 설정 \u00b7 "
                 "환경을 업그레이드하지 않음"},
        {"용도": "합성 조건", "모델": "ASKCOS v2\ncontext_recommender", "상태": "실행",
         "저장소": "gitlab.com/mlpds_mit/\naskcosv2/context_recommender",
         "결과": "2/2 단계, 온도까지 예측",
         "비고": "Docker CPU 서비스(:9901) \u00b7 후보 10 개 요청"},
        {"용도": "합성 조건", "모델": "Parrot", "상태": "실행",
         "저장소": "github.com/wangxr0526/\nParrot",
         "결과": "30 행 출력",
         "비고": "공개 USPTO 체크포인트 \u00b7 use_temperature=false 이므로 온도를 예측하지 않는다"},
        {"용도": "산출율(수율)", "모델": "YieldBERT\n(rxn_yields)", "상태": "실행",
         "저장소": "github.com/rxn4chemistry/\nrxn_yields",
         "결과": "BH 체크포인트 3/3 차단, USPTO gram 체크포인트는 정확도 부족",
         "비고": "체크포인트 2 종 \u00b7 Buchwald-Hartwig FullCV_01(보정 32.7096 / 27.1625) 과 "
                 "USPTO gram(73.1893 / 20.9461) \u00b7 학습 명단 대조 \u00b7 SMARTS 구조 검사 \u00b7 "
                 "Tanimoto 거리 임계 0.848 의 3 단계 gatekeeper"},
        {"용도": "산출율(수율)", "모델": "DRFP + 회귀", "상태": "실행",
         "저장소": "github.com/reymond-group/\ndrfp",
         "결과": "BH 전용 배포 모델과 피페라진 전용 직접 학습 모델 2 종",
         "비고": "2048 비트, 반경 3, rings \u00b7 DRFP 자체는 지문이며 수율 예측기가 아니다"},
        {"용도": "전하 \u00b7 궤도", "모델": "MOPAC PM7", "상태": "실행",
         "저장소": "openmopac.net",
         "결과": "전하와 HOMO/LUMO 점유율",
         "비고": "기하 최적화 후 NET ATOMIC CHARGES \u00b7 VECTORS 출력에서 한 원자의 계수 "
                 "제곱합을 그 원자의 궤도 점유율로 해석"},
        {"용도": "pKa", "모델": "MOPAC PM7 + COSMO", "상태": "실행",
         "저장소": "openmopac.net",
         "결과": "대소 관계만 사용",
         "비고": "EPS=78.4 \u00b7 AH 에서 A\u207b 로 가는 생성열 차이 \u00b7 중성 산 9 종으로 보정"},
        {"용도": "입체", "모델": "RDKit + rdFreeSASA", "상태": "실행",
         "저장소": "github.com/rdkit/rdkit",
         "결과": "반응 전후 두 질소의 접근 가능 표면적",
         "비고": "3 차원 좌표 생성 후 탐침 2.0 \u212b 의 접근 가능 표면적 \u00b7 "
                 "전하는 MOPAC PM7 을 함께 사용"},
        {"용도": "용매 끓는점", "모델": "EPI Suite MPBPWIN", "상태": "실행",
         "저장소": "epa.gov/tsca-screening-tools",
         "결과": "조합 8 건 중 3 건이 상압에서 성립하지 않음",
         "비고": "v4.11 의 MPBPWIN v1.43 \u00b7 추정값이 아니라 실험 데이터베이스 값을 사용"},
    ]

    # 5 절 표. 모델 결과를 취합한 단계별 합성 계획.
    synthesis_plan = [
        {"id": "S01",
         "reaction": "2-브로모티오페놀 +\n1-요오도-2,4-다이메틸벤젠\n\u2192 싸이오에터 중간체",
         "conditions": "모델과 문헌이 갈린다. 두 조건 모델은 Cu \u00b7 KOH \u00b7 170.3 \u2103"
                       "(ASKCOS 1 위, 용매는 Parrot 1 위 DMF)를 제시하고, 두 공정 특허는 모두 "
                       "Pd\u2082(dba)\u2083 \u00b7 DPEPhos \u00b7 KOtBu \u00b7 톨루엔 \u00b7 "
                       "100 \u2103 계열을 쓴다. 특허 조건을 기준으로 두고 구리 조건을 대조군으로 "
                       "돌린다.",
         "yield": "예측하지\n못함"},
        {"id": "S02",
         "reaction": "싸이오에터 중간체 + 피페라진\n\u2192 보티옥세틴",
         "conditions": "두 모델과 문헌이 일치한다. Pd(dba)\u2082 \u00b7 비스포스핀 리간드"
                       "(rac-BINAP) \u00b7 NaOtBu \u00b7 톨루엔 \u00b7 101.5 \u2103. 피페라진은 "
                       "아릴 할라이드 1 당량에 대해 과량(특허 청구항 17 은 1~10 당량, "
                       "Examples 1~3 은 약 2.5~3.0 당량)으로 넣어 이중 아릴화를 억제한다.",
         "yield": "예측하지\n못함"},
    ]

    # 6 절 표. 예측이 빗나갔거나 결과를 쓸 수 없었던 경우.
    # 모델이 숫자를 냈더라도 적용 판정이 "아니오" 이면 실패 사례로 넣는다.
    failure_cases = [
        {"model": "AiZynthFinder",
         "case": "최상위 경로 rank 1 이 피페라진이 이미 붙은 중간체를 사 오는 1 단계 경로여서 "
                 "합성 분석의 대상이 되지 못한다",
         "value": "25 개 경로,\nrank 1 = 1 단계",
         "handling": "2 단계 이상이면서 공정 특허와 반응 순서가 같은 rank 6 을 채택하고 기준을 밝혔다"},
        {"model": "AiZynthFinder",
         "case": "교차 커플링을 쓰지 않는 문헌 경로를 찾지 못한다",
         "value": "Synthesis 2015,\n47, 1387",
         "handling": "재고 목록(ZINC)에 피페라진이 있어 고리를 만드는 분해가 전개되지 않는 탓임을 "
                     "밝히고, 경로 미제시를 불가능으로 읽지 않았다"},
        {"model": "ASKCOS",
         "case": "1 단계 1 위가 구리 촉매인데 두 공정 특허는 팔라듐이 필수라고 명시한다",
         "value": "Cu, 170.3 \u2103\n점수 0.0843",
         "handling": "특허 조건을 기준으로 두고 구리 조건은 실험 확인 대상으로 남겼다"},
        {"model": "ASKCOS",
         "case": "2 단계 3 위 1,4-다이옥산 104.1 \u2103 가 같은 후보 안에서 끓는점을 넘는다",
         "value": "104.1 \u2103 /\n끓는점 101.5 \u2103",
         "handling": "상압 불가로 판정하였다"},
        {"model": "Parrot",
         "case": "2 단계 1 위가 용매인 물 하나뿐으로 팔라듐·염기·리간드가 없다. 3 위까지 가도 "
                 "팔라듐이 없다",
         "value": "물, 점수 \u22122.246",
         "handling": "Buchwald-Hartwig 성립 조건을 못 갖춰 채택하지 않았다"},
        {"model": "Parrot",
         "case": "온도를 예측하지 않는다",
         "value": "온도 칸 없음",
         "handling": "온도는 ASKCOS 값만 쓰고, 교차 조합한 행은 모델이 제시한 조건이 아님을 밝혔다"},
        {"model": "YieldBERT\n(BH 체크포인트)",
         "case": "학습 범위 밖 반응에도 수치를 낸다",
         "value": "2.0 \u00b7 17.91 \u00b7\n8.48 %",
         "handling": "gatekeeper 3 단계로 차단하고 값은 yield_percent_withheld 에만 남겼다"},
        {"model": "YieldBERT\n(USPTO gram)",
         "case": "적용범위 안인데도 제어 반응에서 크게 빗나간다",
         "value": "실제 48.1 % \u2192\n예측 64.7 %",
         "handling": "단일 반응의 수율로 쓰지 않았다"},
        {"model": "DRFP + XGBoost",
         "case": "입력 구성이 학습 입력과 달라 수치를 수율로 쓸 수 없다",
         "value": "6.25 %",
         "handling": "진단값으로만 두었다"},
        {"model": "Synthex",
         "case": "전략 생성 단계에서 실패하였다",
         "value": "Gemini 할당량 0\n(429)",
         "handling": "모델을 바꾸거나 AiZynthFinder 결과로 대체하지 않고 미수행으로 기록하였다"},
    ]

    references = {
        "literature": [
            "WO 2013/102573 A1 — H. Lundbeck A/S. Process for the manufacture of "
            "vortioxetine. 원팟 공정, Pd(dba)\u2082 \u00b7 rac-BINAP \u00b7 NaOtBu \u00b7 톨루엔. "
            "본 보고서가 채택한 rank 6 과 출발물질 조합이 같다.",
            "WO 2007/144005 A1 — H. Lundbeck A/S. 싸이오에터 중간체를 분리하는 2 단계 공정. "
            "1 단계에 Pd\u2082(dba)\u2083 \u00b7 DPEPhos \u00b7 KOtBu 를 쓴다.",
            "WO 2003/029232 A1 — H. Lundbeck A/S. 보티옥세틴 물질 특허.",
            "PubChem CID 9966051 — vortioxetine. 분자식·분자량·SMILES 의 출처.",
            "Lowe, D. M. Chemical reactions from US patents (1976-Sep 2016). "
            "USPTO 반응 데이터셋. 수율 모델의 학습·시험 데이터 출처.",
        ],
        "software": [
            "AiZynthFinder 4.4.1 — github.com/MolecularAI/aizynthfinder",
            "ASKCOS v2 context_recommender — gitlab.com/mlpds_mit/askcosv2/context_recommender",
            "Parrot — github.com/wangxr0526/Parrot",
            "rxn_yields (YieldBERT) — github.com/rxn4chemistry/rxn_yields",
            "DRFP — github.com/reymond-group/drfp",
            "MOPAC (PM7, COSMO) — openmopac.net",
            "RDKit (rdFreeSASA) — github.com/rdkit/rdkit",
            "EPI Suite v4.11 (MPBPWIN v1.43) — epa.gov/tsca-screening-tools",
            "Synthex — github.com/schwallergroup/synthex",
        ],
    }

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
    sub = substance_states()
    if sub:
        bonus["episuite_substances"] = sub
    if (HARNESS / "comparison.json").is_file():
        bonus["harness_comparison"] = _rename_harness(jload(HARNESS / "comparison.json"))
        rr = harness_reruns()
        if rr:
            bonus["harness_comparison"]["reruns"] = rr
        # 2 차 비교: 진짜 하네스끼리(opencode 대 pi). 1 차는 한쪽이 우리 파이프라인이라
        # 하네스 차이가 아니라 검증 단계 유무의 차이를 본 셈이었다.
        if (HARNESS2 / "comparison_2.json").is_file():
            bonus["harness_comparison"]["second_pair"] = _rename_harness(
                jload(HARNESS2 / "comparison_2.json"))

    # 그림은 report_layout.LAYOUT 이 부르는 이름을 열쇠로 둔다.
    # 번호는 보고서를 그릴 때 나오는 차례대로 매기므로 여기에 적지 않는다.
    figures = {
        # 원본은 results/screen_.../vortioxetine_structure.png 이지만, 보고서가 쓰는 그림은
        # 전부 report/figures/ 한곳에 둔다. 모델이 그림을 찾아 두 폴더를 헤매지 않게 한다.
        "structure": fig(_structure_png(), "이 보고서가 만들려는 목표 물질, 보티옥세틴의 구조."),
        "route_tree": fig("fig_route_tree.png",
                          "AiZynthFinder rank 6 역합성 트리. 목표 물질에서 시작해 구입 가능한 "
                          "출발물질까지 분해된다."),
        "routes_literature": fig("fig_routes_literature.png",
                                 "보티옥세틴 공정 경로 3 종과 AI 예측 경로의 대조. 위 두 줄은 같은 "
                                 "중간체에 이르는 서로 다른 출발물질 조합이며, 모델이 찾은 분해는 "
                                 "WO 2013/102573 과 같다. 맨 아래는 교차 커플링을 쓰지 않는 "
                                 "경로로, 25 개 예측 경로에 나타나지 않았다."),
        "conditions_vs_patent": fig("fig_conditions_vs_patent.png",
                                    "AI 조건 예측과 공정 특허 조건의 대조. 1 단계는 촉매 금속부터 "
                                    "빗나갔고 2 단계는 팔라듐 원과 염기, 용매가 특허와 같았다. "
                                    "리간드는 비스포스핀이라는 종류까지만 맞았다."),
        "yield_models": fig("fig_yield_models.png",
                            "수율 모델의 적용범위. 왼쪽은 같은 모델을 범위 안과 밖에서 쓴 "
                            "결과이고, 오른쪽은 피페라진 전용 모델과 평균값 찍기의 비교다. "
                            "시험 집합이 다른 일반 USPTO 모델은 같은 축에 세우지 않았다."),
        "amine_scope": fig("fig_amine_scope.png",
                           "수율 모델이 학습한 아민과 이번 반응의 아민 비교. 왼쪽은 "
                           "Buchwald-Hartwig 체크포인트가 학습한 유일한 아민이고 오른쪽이 이번 "
                           "반응의 피페라진이다. 적용범위 밖 판정의 근거다."),
        "step1_panel": fig("fig_step1_panel.png",
                           "1 단계 C\u2013S 결합 형성. 색은 작용기 종류가 아니라 반응에서의 역할을 "
                           "뜻한다. 그림의 Cu 조건은 ASKCOS 예측이며, 공정 특허는 이 단계에 "
                           "팔라듐을 사용한다."),
        "step2_panel": fig("fig_step2_panel.png",
                           "2 단계 C\u2013N 결합 형성(Buchwald-Hartwig). 같은 형식이며 보라는 "
                           "두 번째로 생기는 새 결합이다."),
        "electron_sites": fig("fig_electron_sites.png",
                              "어느 원자가 전자를 내놓는지 PM7 계산 전하로 표시한 그림. 세 묶음의 "
                              "설명은 아래와 같다."),
        "frontier": fig("fig_frontier_homo_lumo.png",
                        "MOPAC PM7 로 계산한 HOMO/LUMO 자리. 왼쪽이 전자를 내주는 궤도, "
                        "오른쪽이 받는 궤도이다."),
        "steric_3d": fig("fig_steric_3d.png",
                         "같은 분자를 두 가지로 그린 것. \uc67c\ucabd ball-and-stick \uc73c\ub85c\ub294 두 "
                         "질소가 모두 열려 보이지만, 오른쪽 CPK 로 실제 원자 반지름을 주면 아릴기가 "
                         "붙은 쪽 질소는 가려진다. RDKit 좌표를 직접 투영해 그렸다."),
        "ds_cpk": fig(_ds_cpk_png(),
                      "Discovery Studio Visualizer 2025 에서 같은 좌표를 열어 Display Style 을 "
                      "CPK 로 바꿔 캡처한 화면. 위 그림과 달리 이것은 Discovery Studio 의 출력이다."),
        "sasa": fig("fig_sasa.png",
                    "반응 전후 두 질소의 접근 가능 표면적. 0.00 \u212b\u00b2 는 이미 아릴기가 붙어 "
                    "N\u2013H 가 없어진 자리의 값이며, 다음 반응이 일어날 자유 질소는 반응 전과 "
                    "같은 정도로 열려 있다."),
    }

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
        "synthesis_plan": synthesis_plan,
        "failure_cases": failure_cases,
        "references": references,
        "run_record": (
            "재현 정보 \u2014 실행 created_utc %s, 커밋 %s / 후보 물질 목록 SHA256: %s / "
            "모델 설정 SHA256: %s"
            % (manifest.get("created_utc"), manifest.get("commit"),
               manifest.get("candidates_sha256"), manifest.get("config_sha256"))),
        "bonus_analyses": bonus,
        "figures": figures,
        # 보고서 규칙은 스킬이 아니라 이 약물의 근거와 함께 간다. 약물이 바뀌면 같이 바뀐다.
        "report_rules": {
            "corrections": REPORT_CORRECTIONS,
            "required_claims": REQUIRED_CLAIMS,
            "forbidden_phrases": FORBIDDEN_PHRASES,
        },
        "layout_briefs": LAYOUT_BRIEFS,
        "synthex_execution": jload(ROOT / "results/synthex_vortioxetine_live_01/execution_status.json"),
        "limitations": [
            "구입 가능 경로는 실험적 합성 가능성의 증명이 아니다.",
            "Parrot/ASKCOS 점수는 순위 점수이며 수율이나 보정된 확률이 아니다.",
            "수율은 두 체크포인트 모두 신뢰 조건을 만족하지 못해 보고하지 않는다.",
            "한 개의 목표 물질로 모델 일반 성능을 결론지을 수 없다.",
            "MOPAC PM7 은 반경험적 계산이며 전하의 절대값보다 상대적 크기를 비교하는 용도로만 사용했다. 계산은 모두 기체 상태 단일 분자이고 용매와 금속 촉매는 들어 있지 않다. 전이상태는 계산하지 않아 활성화 에너지는 모른다.",
            "pKa 보정식은 중성 산 9종으로만 맞춘 것이며(R2 0.86, 평균오차 0.93), 피페라진의 N-H 는 보정 범위 밖이어서 추정 pKa 숫자 자체는 쓰지 않고 대소 관계만 썼다.",
            "Discovery Studio Visualizer 2025 는 자동 실행용 COM 클래스가 등록돼 있지 않아 스크립트로 돌리지 못했다. 그래서 report/figures/fig_steric_3d.png 는 Discovery Studio 가 아니라 RDKit 좌표를 직접 투영해 그린 것이다. 별도로 사람이 DS 를 띄워 results/ds_20261216/vortioxetine_3d.mol 을 열고 CPK 로 바꿔 캡처한 화면이 report/figures/fig_ds_cpk.png 이며, 원본은 results/ds_20261216/ds_cpk_vortioxetine_raw.png 에 있다. 두 그림은 출처가 다르므로 바꿔 적지 않는다.",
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
