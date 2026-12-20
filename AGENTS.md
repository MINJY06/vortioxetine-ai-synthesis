# AI 작업 지침

보고서를 만들어 달라는 요청을 받으면 아래 순서만 실행한다. 어떤 말로 받았든 같다 —
"이 스킬 참고해서 보고서 작성해줘", "이 저장소의 skill 로 보고서(Word)를 만들어 줘",
저장소 링크 하나와 함께 받은 요청 전부가 여기에 해당한다.
작업 폴더는 이 폴더이고, 이 폴더 밖의 파일은 읽지 않는다.

## 0. 먼저 — 네가 어느 자리에 있는지 가린다

| 네 자리 | 갈 길 |
|---|---|
| 파일을 쓰고 명령을 돌릴 수 있다 (OpenCode, Claude Code 등) | **길 A.** 내려받아 docx 까지 만든다 |
| 채팅창이라 명령을 돌릴 수 없다 (Solar Pro 4 웹 등) | **길 B.** 양식을 채워 글로 내놓는다 |

어느 쪽이든 **되묻고 멈추지 않는다.** 「저장소 클론이 필요합니다」, 「보고서 전문을
생성해 드릴까요」 라고 묻고 끝낸 적이 있다. 둘 다 묻지 말고 자기 자리의 길을 끝까지 간다.

### 길 A — 명령을 돌릴 수 있을 때

**GitHub 웹 페이지의 렌더링된 화면을 읽어 요약하지 않는다. 체크아웃된 로컬 파일을 연다.**

```
git clone https://github.com/MINJY06/vortioxetine-ai-synthesis.git
cd vortioxetine-ai-synthesis
```

저장소가 이미 로컬에 있으면 이 걸음은 건너뛰고 그 폴더에서 1 번부터 시작한다.

1. `pip install -r requirements.txt` 로 `python-docx` 를 설치한다. 이미 있으면 건너뛴다.
   보고서를 만드는 데 필요한 것은 이것뿐이다. 모델 가중치도 `.env` 도 필요하지 않다.
   (`SETUP.md` 의 8 GB 설치 절차는 모델 6 종을 다시 돌릴 때만 해당한다.)
2. `skill/SKILL.md` 를 끝까지 읽는다.
3. `skill/report_template.md` 를 `work/filled.md` 로 복사하고 `【작성: …】` 빈칸 50 개를
   모두 채운다. 양식이 절 제목·표 줄·그림 줄을 정하므로 반드시 양식에서 시작한다.
   `<!-- slot: … -->`, `![설명](…)` 13 줄, `[표: …]` 12 줄, `#`·`##` 제목은 한 글자도
   건드리지 않는다.
4. `python skill/scripts/finish_report.py` 를 실행해 `report/vortioxetine_<오늘날짜>/report.docx`
   를 만든다. 인자 없이 돌리면 `work/filled.md` 를 읽는다.
5. 그림이 들어갔는지 확인하고 파일 경로와 그림·표 개수를 알린다.

```
python -c "import zipfile,sys; z=zipfile.ZipFile(sys.argv[1]); print('images=', len([n for n in z.namelist() if n.startswith('word/media')]))" report/vortioxetine_<날짜>/report.docx
```

`images= 13` 이어야 한다. `images= 0` 이면 4 번을 거치지 않은 것이다.

### 길 B — 채팅에서 링크만 받았을 때

파일을 쓸 수도 명령을 돌릴 수도 없다면 1~5 번은 네 일이 아니다. 그래도 **할 수 있는 일이
있다.** 양식은 이미 저장소에 있고, 네가 채우면 그것이 보고서다. docx 로 굽는 것은 그 글을
받은 사람이 나중에 한 줄로 한다.

```
1. 이 주소를 열어 양식을 끝까지 읽는다
   https://raw.githubusercontent.com/MINJY06/vortioxetine-ai-synthesis/main/skill/report_template.md
2. 【작성: …】 50 개를 글로 바꾼다. 그 밖의 줄은 한 글자도 건드리지 않는다.
3. 채운 파일 전체를 답변에 마크다운 그대로 출력한다. 거기서 끝이다.
```

**그 출력이 최종 보고서다.** 요약본이나 일부만 내놓지 않고, 「이어서 쓸까요」 라고 묻지
않는다. 50 개를 다 채운 전체를 한 번에 낸다.

그림 줄 13 개는 `https://raw.githubusercontent.com/…/report/figures/….png` 로 되어 있다.
**그대로 옮겨 적기만 하면 그 마크다운에서 그림이 보인다.** 받아 오거나 경로를 바꾸거나
「그림은 생략했다」 고 적으면 그림이 사라진다.

받은 사람이 docx 까지 원하면, 그 글을 파일로 저장한 뒤 `python skill/scripts/finish_report.py
<저장한.md>` 한 줄이면 된다고 알려 준다.

## 하지 않는 것

- `python-docx`·`docx`(npm)·그 밖의 무엇으로든 **docx 를 직접 만들기.**
  docx 를 만드는 것은 `generate_report.py` 하나뿐이다.
  `python-docx` 를 **설치**하는 것은 괜찮다. `generate_report.py` 가 그것을 쓴다.
  금지하는 것은 그 라이브러리로 문서를 직접 짜는 일이다.
- 보고서 스크립트를 새로 짜기 (`vortioxetine_report.js` 같은 것).
- 그림 자리에 `[그림 N. …]` 같은 **글자 placeholder 넣기.** 그림 13 장은 코드가 넣는다.
  "그림은 나중에 삽입", "텍스트 버전에서는 생략" 같은 문장을 본문에 적지 않는다.
- 그림을 내려받기, 새로 그리기, 경로를 바꾸기.
- 표 내용·표 번호·그림 번호 적기. 번호는 렌더러가 매긴다. "아래 표", "그림에" 라고만 쓴다.
- `SKILL.md` 나 이 파일을 요약해 보고서 본문에 옮기기. 읽는 사람이 알고 싶은 것은
  보티옥세틴을 어떻게 만드는가이지 이 코드가 어떻게 생겼는가가 아니다.
