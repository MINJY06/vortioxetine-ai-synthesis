# AI 작업 지침

보고서를 만들어 달라는 요청을 받으면 아래 순서만 실행한다. 어떤 말로 받았든 같다 —
"이 스킬 참고해서 보고서 작성해줘", "이 저장소의 skill 로 보고서(Word)를 만들어 줘",
저장소 링크 하나와 함께 받은 요청 전부가 여기에 해당한다.
작업 폴더는 이 폴더이고, 이 폴더 밖의 파일은 읽지 않는다.

## 0. 링크만 받았다면 먼저 내려받는다

**GitHub 웹 페이지의 렌더링된 화면을 읽어 요약하지 않는다. 체크아웃된 로컬 파일을 연다.**
스크립트를 돌리고 그림 13 장을 문서에 넣어야 하므로 웹 화면만으로는 보고서를 만들 수 없다.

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
