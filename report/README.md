# 보고서

이 폴더에는 근거 파일과 **제출본 한 벌**을 둔다. 보고서는 돌릴 때마다 새로 만든다.

| 파일 | 내용 |
|---|---|
| `vortioxetine_evidence.json` | 보고서가 쓰는 모든 수치와 판정의 출처. `skill/scripts/build_evidence_vortioxetine.py` 가 `results/` 에서 읽어 만든다 |
| `report.docx` | 제출본 |
| `report.json` | Solar 가 돌려준 본문 (검증을 통과한 것) |
| `solar_response.txt` | Solar 의 원본 응답 |
| `solar_response_repaired_N.txt` | 계약 위반으로 다시 요청해 받은 응답. 마지막 것이 `report.json` 이 된다 |
| `generation_manifest.json` | 응답 모델 식별자, 추론 강도, 스킬·근거·레이아웃의 SHA256, 계약 위반과 재요청 기록(`contract_attempts` 는 시도마다 무엇이 어긋났고 고쳐졌는지, `contract_errors_remaining` 은 끝까지 남은 것), 그리고 `verify_report.py` 가 통과 뒤 써넣는 `status`·검증 플래그·쪽수·시각 |
| `verification.json` | `verify_report.py` 의 검사 결과. 제출본이 계약을 통과했다는 기록 |

제출본을 두는 이유는 링크만 받은 사람이 돌려 보기 전에 결과부터 볼 수 있어야 하고,
`generation_manifest.json` 이 그 파일을 **누가 어떤 설정으로 썼는지** 증명하기 때문이다.
`response_model` 이 그 기록이다.

**제출본은 한 벌만 둔다.** 새로 만들면 덮어쓴다. 옛 보고서가 쌓여 있으면 어느 것이
제출본인지 헷갈리고, 스킬을 고친 뒤에도 옛 결론이 그대로 남은 파일을 열어 보게 된다.
지난 실행은 git 기록에 있다.

## 보고서 만들기

돌리는 방법이 둘이다. **OpenCode 로 돌리면 Solar 가 끝까지 혼자 한다.**

```
# OpenCode 를 저장소 뿌리에서 띄우고 이렇게 시킨다.
opencode
> skill/report_template.md 의 【작성: …】 50 개를 채워 work/filled.md 에 쓰고
  python skill/scripts/finish_report.py work/filled.md 를 돌려줘.
```

OpenCode 는 Solar 에게 파일을 읽고 쓰는 도구와 명령을 돌리는 도구를 준다. 그래서 세 걸음
전부 Solar 가 한다. 걸음을 짚어 주는 편이 확실하지만, **"이 스킬 참고해서 보고서 작성해줘" 처럼 짧게 시켜도 된다.**
저장소 뿌리의 `AGENTS.md` 에 그 세 걸음을 적어 두었고, OpenCode 는 그 파일을 먼저 읽는다.
예전에는 짧게 시키면 양식을 열지 않고 SKILL.md 를 요약한 시스템 설명서가 나왔고(실제로 세 번 그랬다),
그래서 `AGENTS.md` 에 순서를 고정해 넣었다.

명령을 돌릴 수 없는 자리(웹 채팅 등)에서 받았다면 사람이 셋째 걸음을 한다.

```
1. (양식은 이미 skill/report_template.md 에 있다. 다시 만들려면)
   python skill/scripts/make_template.py \
          --evidence report/vortioxetine_evidence.json \
          --output   skill/report_template.md

2. Solar 에게 skill/report_template.md 의 【작성: …】 50 개를 채운
   전체 파일을 그대로 출력하게 한다. 받은 글을 파일로 저장한다.

3. python skill/scripts/finish_report.py <저장한.md>
   → 검사하고, 그림 13 장·표 12 개를 넣어 docx 를 만들고, 다시 검사한다.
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

절 차례·번호·표 12 개·그림 13 장은 `report_layout.py` 가 정하므로 다시 돌려도 같다.
달라지는 것은 문단의 문장 표현뿐이다.

## 생성 뒤 남는 것

| 파일 | 내용 |
|---|---|
| `report.docx` | 보고서 |
| `report.json` | Solar 가 돌려준 본문 (검증을 통과한 것) |
| `solar_response.txt` | Solar 의 원본 응답 |
| `solar_response_repaired_N.txt` | 계약 위반으로 다시 요청해 받은 응답. 마지막 것이 `report.json` 이 된다 |
| `generation_manifest.json` | 응답 모델 식별자, 스킬·근거·레이아웃의 SHA256, 계약 위반과 재요청 기록 |
| `verification.json` | 검사 결과. 본문 숫자가 전부 근거에 있는지, 표·그림 수와 번호가 맞는지, 쪽수가 20 쪽 안인지 |

생성이 실패하면 `generation_manifest.json` 의 `contract_errors_remaining` 에 **어느 절 어느
문단 자리가 어긋났는지** 남는다. 거기서부터 고친다. 수리를 거쳐 통과한 것은 같은 파일의
`contract_attempts` 에 `repaired: true` 로 남으므로, 둘을 섞어 읽지 않는다.

`status` 는 생성 직후 `generated_pending_verification` 이고, `verify_report.py` 가 통과하면
`verified` 로 바뀌며 `page_count_verified`·`layout_verified`·`verified_pages`·`verified_utc` 가
함께 적힌다. 검증을 돌리지 않으면 `generated_pending_verification` 그대로 남는다.
