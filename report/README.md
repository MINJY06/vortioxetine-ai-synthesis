# 보고서

이 폴더에는 **근거 파일 하나만** 둔다. 보고서는 돌릴 때마다 새로 만든다.

| 파일 | 내용 |
|---|---|
| `vortioxetine_evidence.json` | 보고서가 쓰는 모든 수치와 판정의 출처. `skill/scripts/build_evidence_vortioxetine.py` 가 `results/` 에서 읽어 만든다 |

지난 실행 결과물은 남기지 않는다. 옛 보고서가 폴더에 쌓여 있으면 어느 것이 제출본인지
헷갈리고, 스킬을 고친 뒤에도 옛 결론이 그대로 남은 파일을 열어 보게 된다.
지난 실행은 git 기록에 있다.

## 보고서 만들기

Solar 는 저장소를 **웹으로 읽는다.** 파이썬을 돌리지 못하고 그림 파일을 문서에 넣지도
못한다. 그래서 Solar 의 몫은 양식을 **글로 채워 주는 것**까지이고, 나머지는 여기에서
한 줄로 끝낸다.

```
1. (양식은 이미 report/report_template.md 에 있다. 다시 만들려면)
   python skill/scripts/make_template.py \
          --evidence report/vortioxetine_evidence.json \
          --output   report/report_template.md

2. Solar 에게 report/report_template.md 의 【작성: …】 48 개를 채운
   전체 파일을 그대로 출력하게 한다. 받은 글을 파일로 저장한다.

3. python skill/scripts/finish_report.py <저장한.md>
   → 검사하고, 그림 13 장·표 10 개를 넣어 docx 를 만들고, 다시 검사한다.
```

그림은 전부 `report/figures/` 에 있고, 근거 파일에는 저장소 뿌리 기준 상대 경로로
적혀 있다. 절대 경로를 적으면 저장소를 옮기는 순간 그림을 못 찾는다.

### 아래는 자세한 설명

```
python skill/scripts/build_evidence_vortioxetine.py          # 근거 파일 (이미 있으면 건너뛴다)
python skill/scripts/generate_report.py --evidence report/vortioxetine_evidence.json --output-dir report/<새 폴더>
python skill/scripts/verify_report.py --report report/<새 폴더> --evidence report/vortioxetine_evidence.json
```

`--output-dir` 는 **없는 폴더**여야 한다. 기존 결과를 덮어쓰지 않는다.

## 누가 무엇을 쓰는가

본문 문장은 전부 Solar Pro 4 가 쓴다. **사람이 본문을 고치지 않는다.**
글이 어색하면 보고서가 아니라 아래를 고치고 다시 생성한다.

| 고칠 곳 | 무엇을 |
|---|---|
| `skill/scripts/report_layout.py` | 절 차례, 문단 자리와 각 자리가 말할 내용, 표·그림의 위치 |
| `skill/scripts/generate_report.py` | 표의 내용, 서식, 검사 규칙 |
| `skill/SKILL.md` | 문체, 금지 서술, 계산으로 바로잡은 결론 |

절 차례·번호·표 10 개·그림 13 장은 `report_layout.py` 가 정하므로 다시 돌려도 같다.
달라지는 것은 문단의 문장 표현뿐이다.

## 생성 뒤 남는 것

| 파일 | 내용 |
|---|---|
| `report.docx` | 보고서 |
| `report.json` | Solar 가 돌려준 본문 (검증을 통과한 것) |
| `solar_response.txt` | Solar 의 원본 응답 |
| `generation_manifest.json` | 응답 모델 식별자, 스킬·근거·레이아웃의 SHA256, 계약 위반과 재요청 기록 |
| `verification.json` | 검사 결과. 본문 숫자가 전부 근거에 있는지, 표·그림 수와 번호가 맞는지, 쪽수가 20 쪽 안인지 |

생성이 실패하면 `generation_manifest.json` 의 `contract_errors` 에 **어느 절 어느 문단 자리가
어긋났는지** 남는다. 거기서부터 고친다.
