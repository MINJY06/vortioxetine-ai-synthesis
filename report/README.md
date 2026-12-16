# 보고서

최종 제출본: **`vortioxetine_20261216_04/report.docx`** (15쪽, 20쪽 제한 안)

본문 서술은 전부 Solar Pro 4(`solar-pro4-260806`)가 작성했다. 사람이 본문을 고치지 않았다.
품질을 바꿔야 할 때는 보고서가 아니라 `skill/SKILL.md`의 프롬프트를 고치고 다시 생성한다.

## 폴더

| 폴더 | 상태 | 내용 |
|---|---|---|
| `vortioxetine_evidence.json` | — | 1~3회차 근거 데이터 |
| `vortioxetine_evidence_v2.json` | — | **최종 근거 데이터.** Synthex 실행 기록 포함 |
| `vortioxetine_20261216/` | 실패 | Solar 응답 JSON이 배열을 닫지 않아 파싱 실패. 기록으로 남김 |
| `vortioxetine_20261216_02/` | 성공 | 스킬에 JSON 모드·복구 단계 추가 후 생성. 리도카인 사례가 본문에 새어 들어감 |
| `vortioxetine_20261216_03/` | 성공 | SKILL.md에서 타 약물 지시문 일부 제거. 잔재 7줄이 남아 있었음 |
| `vortioxetine_20261216_04/` | **최종** | 잔재 전부 제거 + Synthex를 보티옥세틴으로 직접 실행해 실패 기록 확보 |

네 번의 실행을 모두 남긴 이유는, 보고서를 손대지 않고 **스킬만 고쳐서** 품질을 올린 과정이
채점 항목(스킬 활용 보고서 재현성)의 근거이기 때문이다. 각 폴더의
`generation_manifest.json`에 요청 모델, 응답 모델 ID, 스킬 SHA256, 근거 SHA256이 들어 있다.

## 다시 만드는 법

```bash
python skill/scripts/build_evidence_vortioxetine.py --output report/<새 근거>.json
python skill/scripts/generate_report.py \
    --evidence report/<새 근거>.json \
    --output-dir report/<새 폴더>
```

`.env`에 다음이 필요하다. 키는 저장소에 올리지 않는다.

```
UPSTAGE_API_KEY=<학교 AIMy 키 또는 Upstage 키>
UPSTAGE_BASE_URL=https://factchat-cloud.mindlogic.ai/v1/gateway
SOLAR_MODEL=solar-pro4
```

`generate_report.py`는 모델이 `solar-pro4`가 아니면 실행을 거부한다.

## 검증한 것 / 안 한 것

`vortioxetine_20261216_04/layout_verification.json`에 기록했다.

확인함 — 쪽수 15(Word 렌더링), 그림 7장 삽입, 표 2개 삽입, 보고서의 모든 수치가 근거
데이터와 일치(차이는 반올림 표기뿐), 이전 실행의 타 약물 물질명 미등장.

확인 안 함 — 화학적 타당성의 전문가 검토. **AI 검증 로그(학교 제출물)는 본인이 직접 작성해야 한다.**

## 그림

`figures/` 폴더의 6장과 `results/screen_*/vortioxetine_structure.png` 1장이 본문에 삽입된다.
