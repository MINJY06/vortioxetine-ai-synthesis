# 보고서

최종 제출본: **`vortioxetine_20261217_11/report.docx`** (20쪽, 20쪽 제한 안)

본문 서술은 전부 Solar Pro 4(`solar-pro4-260806`)가 작성했다. 사람이 본문을 고치지 않았다.
품질을 바꿔야 할 때는 보고서가 아니라 `skill/SKILL.md`의 프롬프트와
`skill/scripts/generate_report.py`의 형식 계약을 고치고 다시 생성한다.

## 근거 데이터

| 파일 | 내용 |
|---|---|
| `vortioxetine_evidence.json` | 1~3회차 근거 |
| `vortioxetine_evidence_v2.json` | 4회차 근거. Synthex 실행 기록 포함 |
| `vortioxetine_evidence_v3.json` | 피페라진 전용 수율 모델 + 보너스 분석 4종 추가 |
| `vortioxetine_evidence_v4.json` | 하네스 비교 결과 추가 |
| `vortioxetine_evidence_v5.json` | **최종 근거.** Discovery Studio CPK 캡처까지 포함 |

## 실행 기록

| 폴더 | 상태 | 무엇이 문제였고 스킬을 어떻게 고쳤나 |
|---|---|---|
| `vortioxetine_20261216/` | 실패 | Solar 응답 JSON이 배열을 닫지 않아 파싱 실패 → 스킬에 JSON 모드와 복구 단계 추가 |
| `vortioxetine_20261216_02/` | 성공 | 리도카인 사례가 본문에 새어 들어감 → SKILL.md의 타 약물 지시문 제거 |
| `vortioxetine_20261216_03/` | 성공 | 잔재 7줄이 남아 있었음 → 전부 제거 |
| `vortioxetine_20261216_04/` | 성공 | Synthex를 보티옥세틴으로 직접 실행해 실패 기록 확보 |
| `harnessA_v3/` | 성공 | 보너스 분석 4종과 11번째 절(보충 분석)을 넣은 첫 실행 |
| `harnessB_v3/` | 참고 | 같은 스킬·근거를 opencode 하네스에 준 결과. 섹션 계약을 어겨 15개를 냄 |
| `vortioxetine_20261216_05/` | 거부 | 절마다 문단이 1개뿐 → 계약에 문단 수 하한 추가 |
| `vortioxetine_20261216_06/` | 거부 | 문단은 늘었으나 한 문장짜리 → 문단·본문 글자수 하한 추가 |
| `vortioxetine_20261216_07/` | 거부 | 본문이 불어나 21쪽 → 본문 글자수 상한 추가 |
| `vortioxetine_20261216_08/` | 실패 | 문단 수 상한에 막히자 같은 id의 섹션을 또 만듦 → 상한을 넓히고 **id 중복 금지** 규칙 추가 |
| `vortioxetine_20261216_09/` | 이전 최종 | 계약을 전부 통과. 19쪽, 11절, 문단 79개, 그림 10장, 표 3개 |
| `vortioxetine_20261217_10/` | 이전 | 같은 본문을 `--render-only`로 다시 그렸다. 1·2단계를 한 장에 몰아 그리던 그림을 빼고 단계별 패널 2장을 넣어 그림 11장. 19쪽 |

아홉 번의 실행을 모두 남긴 이유는, 보고서를 손대지 않고 **스킬만 고쳐서** 품질을 올린 과정이
채점 항목(스킬 활용 보고서 재현성)의 근거이기 때문이다. 각 폴더의
`generation_manifest.json`에 요청 모델, 응답 모델 ID, 스킬 SHA256, 근거 SHA256,
복구 횟수와 계약 위반 내역이 들어 있다.

## 보고서 형식 계약

`skill/scripts/generate_report.py` 맨 위에 상수로 있다. 어기면 Solar에게 어긴 자리를
알려 주고 다시 요청한다(최대 2회). 사람이 본문을 고치는 일은 없다.

| 항목 | 값 | 왜 |
|---|---|---|
| 섹션 수 | 정확히 11개, 순서 고정, id 중복 금지 | 08회차에서 상한에 막힌 모델이 같은 id를 또 만들었다 |
| 절당 문단 | 2~12개 | 05회차가 절마다 한 문단으로 뭉쳤다 |
| 문단 길이 | 110자 이상 | 06회차가 한 문장짜리 문단을 늘어놓았다 |
| 본문 전체 | 8,500~16,000자 | 07회차가 21쪽이 되어 제한을 넘겼다 |
| 쪽수 | 20쪽 이하 | 과제 제한. 실제 판정은 `verify_report.py`가 Word로 센다 |

## 다시 만드는 법

```bash
python skill/scripts/build_evidence_vortioxetine.py --output report/<새 근거>.json
python skill/scripts/generate_report.py --evidence report/<새 근거>.json --output-dir report/<새 폴더>
python skill/scripts/verify_report.py --report report/<새 폴더> --evidence report/<새 근거>.json
```

`.env`에 다음이 필요하다. 키는 저장소에 올리지 않는다.

```
UPSTAGE_API_KEY=<학교 AIMy 키 또는 Upstage 키>
UPSTAGE_BASE_URL=https://factchat-cloud.mindlogic.ai/v1/gateway
SOLAR_MODEL=solar-pro4
```

`generate_report.py`는 모델이 `solar-pro4`가 아니면 실행을 거부한다.
API를 더 쓸 수 없을 때는 이미 받아 둔 응답을 `--adopt <응답파일>`로 검증·렌더링할 수 있다.
본문을 사람이 고치는 경로는 어느 쪽에도 없다.

## 검증한 것 / 안 한 것

`vortioxetine_20261217_11/verification.json`에 기록했다.

## 초안에 단 메모를 어떻게 처리했는가

초안 `vortioxetine_20261216_09/report.docx` 에 메모 19개가 달렸다. 그림에 관한 것은 바로 고쳤고, 본문 글에 관한 것은 **보고서를 직접 손대지 않고 스킬을 고쳤다**. 과제 규정이 그렇다.

| 구분 | 개수 | 처리 |
|---|---|---|
| 그림 | 8 | 단계별 패널 분리, 설명 상자 제거, DS 배경 흰색, 수율 그래프 추가, 구조 그림 위치 이동 |
| 본문 글 | 11 | `skill/scripts/generate_report.py` 의 프롬프트 규칙 9~16 과 검사기에 반영 |

본문 글은 Solar Pro 4 만 쓸 수 있는데 학교 AIMy 크레딧이 소진(HTTP 402)되어 재생성하지 못했다. 크레딧이 돌아오면 아래 한 줄로 메모가 반영된 본문이 나온다.

```
python skill/scripts/generate_report.py --evidence report/vortioxetine_evidence_v8.json --output-dir report/<새 폴더>
```

규칙이 실제로 메모를 잡는지는 확인했다. 현재 본문(run 09)을 새 검사기에 넣으면 제목이 한국어라는 점, 요약이 4문단이라는 점, methods 에 실행 시각이 적혀 있다는 점, conditions_yield 의 네 문단에 숫자가 13~15개씩 들어 있다는 점, limitations 가 10문단이라는 점이 모두 걸린다.

확인함 — 섹션 계약 일치, 쪽수 19(Word 렌더링), 그림 10장·표 3개 삽입,
본문 숫자 328개가 전부 근거 데이터에 있음(차이는 반올림과 백분율 표기뿐),
현재 대상이 아닌 약물명 0건, 실행하지 않은 도구를 출처로 적은 곳 0건.

확인 안 함 — 화학적 타당성의 전문가 검토. **AI 검증 로그(학교 제출물)는 본인이 직접 작성해야 한다.**

## 그림

`figures/` 폴더의 9장과 `results/screen_*/vortioxetine_structure.png` 1장, 모두 10장이 본문에 삽입된다.
그중 `fig_ds_cpk.png` 는 Discovery Studio Visualizer 2025 를 사람이 직접 띄워 CPK 로 바꾼 뒤
캡처한 화면이고, `fig_steric_3d.png` 는 RDKit 좌표로 그린 것이다. 출처가 다르므로 바꿔 적지 않는다.
