# 환경 설정 (재현용)

> 현재 실행 기준은 README.md 및 skill/configs/project_scope.json입니다. SynthEx는 기존 버전의 API 연결만 허용하고 기능 업데이트는 하지 않습니다. 아래 설치·데모 내용은 과거 기록이며 API 연결 성공의 증거가 아닙니다. 과거 PASS=6은 이번 실행 결과가 아닙니다. Yield-BERT 원시 출력의 0~1 수율 해석은 잘못되어 정정했습니다. 학습 코드는 라벨을 표준화하므로 대응 평균·표준편차와 단위를 검증해야 합니다. 아래 reset --hard 등의 과거 복구 명령은 사용자 작업을 삭제할 수 있으므로 현재 체크아웃에서 실행하지 마세요.

최종 프로젝트: 합성 경로·조건·산출율 예측 → Solar Pro 4가 skill을 읽고 보고서 작성.
이 문서는 **환경**만 다룬다. skill과 보고서는 `skill/`, `report/`에 따로 만든다.

## 폴더

| 경로 | 내용 |
|---|---|
| `external/` | 6개 모델 저장소 클론 (git에서 제외) |
| `models/` | 모델 가중치·데이터 (git에서 제외) |
| `skill/` | 제출할 skill (Solar Pro 4가 읽는 파일) |
| `report/` | 생성된 보고서 (docx/pdf) |
| `work/` | 중간 산출물 (git에서 제외) |
| `skill/scripts/check_env.py` | 환경 점검 |

## 모델 ↔ 실행 환경

| 역할 | 모델 | 저장소 | 실행 환경 | 비고 |
|---|---|---|---|---|
| 합성 경로 | AiZynthFinder 4.4.1 | MolecularAI/aizynthfinder | Windows conda `aizynth` (py3.10) | 공개 모델은 `models/aizynthfinder`에 다운로드 |
| 합성 경로 | SynthEx (`submission` 브랜치) | schwallergroup/synthex | Windows conda `synthesis-main` (py3.11) | 오프라인 데모는 키 불필요, 라이브는 Gemini 키 필요 |
| 합성 조건 | ASKCOS context_recommender | gitlab.com/mlpds_mit/askcosv2/context_recommender | Docker (CPU 서비스, :9901) | 모델은 Dropbox에서 ASKCOS 저장소 안의 `scripts/download_trained_models.sh` 로 받음 (우리 저장소 파일이 아니다) |
| 합성 조건 | Parrot | wangxr0526/Parrot | WSL Ubuntu conda `parrot` (py3.7) | Linux 전용, 모델은 Google Drive(gdown) |
| 산출율 | rxn_yields (Yield-BERT) | rxn4chemistry/rxn_yields | WSL Ubuntu conda `yields` (py3.6) | 저장소가 1.2GB라 `data/`, `trained_models/`, `nbs/` 제외 sparse 클론 |
| 산출율 | DRFP | reymond-group/drfp | `synthesis-main`에 pip -e | 지문(fingerprint) 생성기 |

## 추가 점수용 도구

| 도구 | 상태 |
|---|---|
| MOPAC 23.2.5 | 설치됨: `C:\Users\AMOS\miniforge3\envs\mopac-env\Library\bin\mopac.exe` |
| Discovery Studio Visualizer 2025 | 설치됨: `C:\Program Files\BIOVIA\Discovery Studio 2025\bin\DiscoveryStudio2025.exe`. GUI 전용이며 자동 실행용 COM 클래스(`Accelrys.DiscoveryStudio`)는 ProgID 만 있고 CLSID 가 비어 있어 스크립트로 돌릴 수 없다. **CPK 화면은 손으로 띄워 캡처했다** (`report/figures/fig_ds_cpk.png`). 아래 절차 참고. |
| EPI Suite 4.11 (MPBPWIN) | 사용 가능: `D:\ai_organic_synthesis\_downloads\episuite\extracted`. 관리자 권한이 없어 정식 설치 대신 MSI 관리자 추출을 썼다. 아래 재현 절차 참고. |
| opencode | 설치됨. pi, feynman은 미설치 (하네스 비교용) |

## 사용자가 직접 해야 하는 것

1. **`.env`에 Solar Pro 4 키 입력** — `.env.example`을 복사해 `.env`로 쓴다.
   `UPSTAGE_API_KEY=` 뒤에 따옴표 없이 값만 붙여넣는다. 경로는 둘 중 하나다.

   | 경로 | 키 발급 | `UPSTAGE_BASE_URL` |
   |---|---|---|
   | 학교 AIMy 게이트웨이 (학교 크레딧) | 덕성포털 → AIMy → API Gateway | `https://factchat-cloud.mindlogic.ai/v1/gateway` |
   | Upstage 본사 직결 (본인 결제) | <https://console.upstage.ai/api-keys> | `https://api.upstage.ai/v1` |

   AIMy 게이트웨이의 키는 `up_`으로 시작하지 않는다. 이 경우 `api.upstage.ai`로
   보내면 401이 나므로 base_url을 반드시 게이트웨이 주소로 바꿔야 한다.

   넣은 뒤 확인:
   ```powershell
   python skill\scripts\check_solar.py
   ```
2. (선택) SynthEx 라이브 실행용 `GEMINI_API_KEY`
3. Discovery Studio 에서 CPK 직접 보기 — **이미 수행했습니다.** 결과는
   `report/figures/fig_ds_cpk.png`(보고서용, 검은 여백만 잘라냄)과
   `results/ds_20261216/ds_cpk_vortioxetine_raw.png`(원본 722×616)에 있습니다.
   다시 떠 보려면:

   `results/ds_20261216/vortioxetine_3d.mol` 을 Discovery Studio 로 연 뒤,
   구조 위에서 **우클릭 → Display Style → CPK → Apply**.
   원자 번호 13번이 아릴기에 붙은 질소, 16번이 남아 있는 자유 질소다.
   보고서의 CPK 그림은 RDKit 으로 그린 것이므로, DS 화면을 쓰려면
   그림을 따로 저장해 `report/figures/` 에 넣고 근거 JSON 의 출처 표기를 바꿔야 한다.
4. ASKCOS 쓰기 전 `docker start context_recommender`

## EPI Suite 재현 절차

관리자 권한 없이 쓰는 방법이다. 정식 설치(`msiexec /i ... /qn`)는 오류 1925
(per-machine 설치 권한 없음)로 실패한다.

```powershell
# 1. EPA 공식 설치 파일 내려받기 (73.8 MB)
curl -L -o episetup_v411_3.exe "https://www.epa.gov/sites/default/files/2015-09/episetup_v411_3.exe"
```

```powershell
# 2. WinZip 자체압축 안의 MSI 꺼내기 (파이썬 zipfile 로 열린다)
python -c "import zipfile; zipfile.ZipFile('episetup_v411_3.exe').extractall('msi')"
```

```powershell
# 3. 설치 대신 MSI 관리자 추출 (권한 상승 불필요)
msiexec /a msi\epiwebsetup.msi /qn TARGETDIR="D:\ai_organic_synthesis\_downloads\episuite\extracted"
```

```powershell
# 4. 끓는점·녹는점 받아오기 (GUI 창 제어로 실행된다)
powershell -ExecutionPolicy Bypass -STA -File skill\scripts\run_episuite_mpbp.ps1 `
  -EpiDir "D:\ai_organic_synthesis\_downloads\episuite\extracted" `
  -Out results\episuite_20261216\mpbp_raw.json
```

MPBPWIN 은 명령행 출력을 지원하지 않아 창을 띄워 제어한다. 창은 화면 밖으로 옮기므로
작업을 가리지 않지만, 결과를 받아오는 데 **윈도 클립보드를 사용한다**. 실행 중에는
클립보드 내용이 바뀐다.

## Solar Pro 4 호출 설정

| 항목 | 값 |
|---|---|
| base_url | `https://factchat-cloud.mindlogic.ai/v1/gateway` (AIMy) 또는 `https://api.upstage.ai/v1` (본사) |
| model | `solar-pro4` |
| 형식 | OpenAI 호환 (openai 패키지 그대로 사용) |

`skill/lib/solar.py`가 `.env`를 읽어 클라이언트를 만든다. python-dotenv 없이도 동작하며,
오류 메시지에서 키 값을 가린다.

```
skill/lib/solar.py     load_env() / get_client() / model_name() / ask()
                       reasoning_effort() / context_tokens() / max_output_tokens()
skill/scripts/check_solar.py      연결 확인 (키 값은 출력하지 않음)
skill/scripts/check_reasoning.py  추론 강도가 실제로 먹는지 확인
```

`.env` 로 정하는 호출 설정은 셋이다. 자세한 뜻은 `skill/SKILL.md` 의 「Solar 호출 설정」에 있다.

| 변수 | 기본값 | 뜻 |
|---|---|---|
| `SOLAR_CONTEXT_TOKENS` | 500000 | 이 모델이 한 번에 받는 입력+출력 토큰 수 |
| `SOLAR_MAX_OUTPUT_TOKENS` | 32768 | 응답 길이 상한 |
| `SOLAR_REASONING_EFFORT` | (비움) | 추론 강도. 비우면 모델 기본값 |

**OpenCode 로 돌릴 때는 이 값들이 쓰이지 않는다.** 저장소 루트 `opencode.json` 의
`provider.aimy-solar.models.solar-pro4` 안에 `body.reasoning_effort` 로 따로 적어 두었다.
파이썬이 API 를 직접 부르는 길과 OpenCode 로 가는 길이 서로 다르므로 둘 다 둔다.
`opencode.json` 에는 `skills.paths` 와 기본 `model` 도 있어야 한다. `skills.paths` 가 없으면
OpenCode 가 스킬을 아예 읽지 않는다.

## 점검

```powershell
C:\Users\AMOS\miniforge3\envs\synthesis-main\python.exe skill\scripts\check_env.py
```

`check_env.py`는 import와 파일 존재만 본다. 실제 동작은 아래 표로 따로 확인했다.

## 동작 확인 결과

| 모델 | 확인 방법 | 결과 |
|---|---|---|
| AiZynthFinder | 아스피린 `CC(=O)Oc1ccccc1C(=O)O`, iteration 30 | 경로 9개, top score 0.998 |
| SynthEx | `python demo/run_demo.py` | `SynthEx offline demo: PASS` |
| ASKCOS context_recommender | `/api/v1/condition_cleaned`에 README 샘플 반응 | 조건 5건, README 샘플 출력과 일치 |
| DRFP | `DrfpEncoder.encode` | 2048비트 지문 생성 |
| rxn_yields | 과거 USPTO 모델 원시 추론 2건 | 0.18 / 0.22는 수율로 확정할 수 없음. 학습 역표준화 통계 확인 필요 |
| Parrot | 에스터화 등 반응 2건 조건 예측 | 조건 30행. 에스터화 top-1 = H2SO4 / EtOH |

**전체 검증: PASS=6 FAIL=0** (`bash skill/scripts/verify_models.sh`)

ASKCOS는 컨테이너라 재부팅하면 멈춘다. 쓰기 전에 확인·시작할 것.

```powershell
docker start context_recommender
curl.exe -s http://127.0.0.1:9901/health
```

## 재현 시 걸린 문제 (중요)

### 1. git이 LF를 CRLF로 바꿔 파일이 깨짐

`core.autocrlf=true`(Windows git 기본값)면 클론할 때 텍스트 파일이 CRLF로 바뀐다. 두 군데서 터졌다.

- ASKCOS 저장소의 `scripts/download_trained_models.sh` 가 Linux 에서 문법 오류로 실패
- SynthEx가 JSON 체크포인트 digest 검증에 실패

클론 후 저장소마다 아래를 실행해 LF로 되돌렸다.

```powershell
git -C <repo> config core.autocrlf false
git -C <repo> config core.eol lf
git -C <repo> rm --cached -r -q .
git -C <repo> reset --hard
```

`git checkout -- .`만으로는 복원되지 않는다. 인덱스를 비운 뒤라 `reset --hard`가 필요하다.

### 2. SynthEx가 Windows에서 digest 불일치로 중단

`artifacts.py`가 digest는 `\n` 기준으로 계산하면서 `write_text()`로 쓸 때는 Windows 기본 변환이 걸려
`\r\n`으로 저장된다. 그래서 다시 읽을 때 해시가 달라진다. 저장소 README에 적힌 검증 환경이
macOS/Ubuntu뿐이라 Windows에서만 발생한다.

`skill/patches/synthex-windows-newline.patch`로 `write_text(..., newline="\n")` 2곳을 고쳤다. 적용:

```powershell
git -C external\synthex apply ..\..\skill\patches\synthex-windows-newline.patch
```

### 3. Zenodo 다운로드가 반복해서 끊김

AiZynthFinder의 `download_public_data`는 중단된 파일을 이어받지 않고 넘어가서,
**손상된 ONNX 파일이 조용히 남는다.** `uspto_model.onnx`가 91.5MB 대신 5.7MB로 남아
`InvalidProtobuf` 오류가 났다. 받은 뒤 반드시 MD5를 확인할 것.

| 파일 | 크기 | MD5 |
|---|---|---|
| `uspto_model.onnx` | 91,518,243 | `b466a436b6a8eceaba8c14ef5e2a88c8` |
| `uspto_filter_model.onnx` | 16,788,859 | `ab0df54b62a0aeceecd68051f8dc3f2e` |
| `uspto_ringbreaker_model.onnx` | 15,036,094 | `2aa7ee99d29a910369e723a73fc13044` |

### 4. rxn_yields 저장소가 1.2GB

`data/`, `nbs/`를 뺀 sparse 클론으로 받고, 산출율 예측에 쓸 `trained_models/uspto`만 포함했다.

### 5. Parrot은 5개 zip 중 2개만 필요

추론에는 `Parrot_train_in_USPTO_Condition_enhance`(모델)와
`USPTO_condition_final`(라벨 vocab)만 쓴다. 나머지 3개는 사전학습용이라 받지 않았다.

### 6. rxn_yields 환경의 rdkit이 boost 링크 오류로 깨짐

`import rdkit`은 통과하는데 `from rdkit import Chem`에서 아래로 죽는다.

```
ImportError: libRDKitmaeparser.so.1: undefined symbol:
_ZN5boost9iostreams4zlib8deflatedE
```

conda-forge의 `boost-cpp 1.72.0 he72f1d9_7`에 들어 있는 `libboost_iostreams`가
zlib 지원 없이 빌드돼 있어서, RDKit의 maeparser가 찾는 심볼이 없다.
README가 지정한 `rdkit=2020.03.3`과 `2020.09.1` 모두 같은 오류가 난다.

`rdkit=2021.03.5`로 올리면 `boost-cpp 1.74.0 h75c5d50_8`이 따라오면서 해결된다.

```bash
conda activate yields
conda install -y -c conda-forge rdkit=2021.03.5
python -c "from rdkit import Chem; print(Chem.MolToSmiles(Chem.MolFromSmiles('CCO')))"
```

**교훈: `import <pkg>`만으로는 네이티브 라이브러리 로딩을 확인할 수 없다.**
이 프로젝트의 환경 점검은 반드시 실제 예측까지 돌려서 판단한다.

### 7. Git Bash에서 wsl.exe 호출 시 경로가 깨짐

Git Bash가 `/mnt/c/...`를 `C:/Program Files/Git/mnt/c/...`로 변환해서
`No such file or directory`가 난다. `MSYS_NO_PATHCONV=1`을 앞에 붙인다.

```bash
MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu -- bash /mnt/c/.../script.sh
```

### 8. Parrot 환경에 누락된 패키지

`envs_cpu.yaml`을 다 설치하지 않고 핵심만 깔면 `inference.py`가 단계적으로 멈춘다.
추론 경로에서 실제로 필요한 것은 아래 셋이다.

```bash
conda activate parrot
pip install tensorboardX 'ipython==7.34.0' 'bertviz==1.4.0'
```

`models/utils.py`가 주의 시각화(attention viz)용으로 IPython과 bertviz를 최상단에서
import하기 때문에, 시각화를 쓰지 않아도 설치해야 한다.

### 9. SynthEx 데모는 반드시 저장소 안에서 실행

`run_demo.py`는 CWD 기준으로 `runs/`를 만든다. 프로젝트 루트에서 실행하면
엉뚱한 위치에 `runs/`가 생기고, 두 번째 실행부터 `output directory already exists`로 실패한다.

```bash
cd external/synthex && python demo/run_demo.py
```

### 10. Parrot 추론은 CPU에서 `--gpu -1`

`--gpu` 기본값이 0이라 CUDA를 찾다가 실패한다. CPU에서는 `-1`을 넘긴다.

```bash
python inference.py --gpu -1   --config_path configs/config_inference_use_uspto.yaml   --input_path test_files/input_smoke.txt   --output_path test_files/pred.csv --num_workers 2
```

설치가 끝났으면 이후로는 WSL 명령을 직접 칠 필요가 없습니다. 스킬 스크립트가 대신 호출합니다.

```powershell
python skill\scripts\predict_conditions_parrot.py --input skill\inputs\vortioxetine_reactions.txt --output results\conditions_<실행ID>\parrot_conditions.json
```

이 스크립트가 `wsl.exe -d Ubuntu` 로 conda 환경 `parrot` 을 활성화하고 공식 `inference.py` 를
호출한 뒤, 결과 CSV 를 다른 모델과 같은 JSON 형식으로 정리합니다. 실패하면 stderr 를 담은
실패 기록을 남기고 종료합니다. 반응 2건에 약 22초 걸립니다.

## 하네스 비교 재현 절차

같은 스킬·근거를 다른 하네스에 주고 결과를 비교합니다. `opencode.json`은 이 저장소 안에
따로 두었습니다. **사용자의 전역 `opencode.json`은 건드리지 않습니다.**

1. Solar를 AIMy 게이트웨이로 쓰도록 프로젝트 설정이 이미 `opencode.json`에 있습니다.
   API 키는 `{env:UPSTAGE_API_KEY}`로 참조하므로 파일에 키가 들어가지 않습니다.

```powershell
$env:UPSTAGE_API_KEY = (Select-String -Path .env -Pattern '^UPSTAGE_API_KEY=' | ForEach-Object { $_.Line -replace '^UPSTAGE_API_KEY=','' })
```

2. 연결 확인:

```powershell
opencode run --model aimy-solar/solar-pro4 "Reply with exactly: HARNESS_OK"
```

3. 과제를 **파일로** 주고 실행합니다. 긴 과제문을 명령행 인자로 넘기면
   opencode가 부트스트랩 단계에서 멈추는 일이 있었습니다(20분 무응답).

```powershell
opencode run --model aimy-solar/solar-pro4 "skill/inputs/harness_task.md 를 읽고 거기 적힌 대로 수행하라."
```

4. 두 결과를 비교합니다. 2026-12-16 에 쓴 `..._v3.json` 과 `harnessA_v3/` 는 지금 저장소에
   없습니다. 보고서는 돌릴 때마다 새로 만들고 지우기 때문입니다(`report/README.md`).
   그때의 비교 결과만 `results/harness_20261216/comparison.json` 에 남아 있습니다.

```powershell
python skill/scripts/compare_harness.py `
  --evidence report/vortioxetine_evidence.json `
  --a <A 하네스 출력 폴더>/report.json --a-label "generate_report.py" `
  --b <B 하네스 출력 폴더>/report.json --b-label "opencode" `
  --out results/harness_20261216/comparison.json
```

## 학교 AIMy 크레딧 소진 시

게이트웨이가 HTTP **402**를 돌려주면 크레딧이 없는 것입니다. 이미 받아 둔 Solar 응답이
있다면 사람이 본문을 고치지 않고도 검증·렌더링할 수 있습니다.

이미 받아 둔 Solar 응답의 형태에 따라 길이 둘입니다.

```powershell
# (가) 채워진 양식(마크다운)을 받아 둔 경우 — 지금 쓰는 길
python skill/scripts/finish_report.py <받아 둔 양식.md>

# (나) 문단 48 개가 담긴 JSON 을 받아 둔 경우 — 예전 길
python skill/scripts/generate_report.py `
  --evidence report/vortioxetine_evidence.json `
  --output-dir report/<폴더> --adopt <받아 둔 응답.json>
```

`--adopt` 는 **JSON** 을 읽습니다(`json.loads`). 확장자가 `.txt` 라도 안에 든 것이 JSON 이어야
합니다. 둘 다 형식 계약 검사를 그대로 통과시켜야 하고, 통과하지 못하면 아무것도 쓰지
않습니다. 본문을 사람이 손으로 고치는 경로는 어디에도 없습니다.

## 보고서를 만드는 길

환경이 다 되었으면 보고서는 세 걸음이다. 자세한 것은 `report/README.md` 에 있다.

```powershell
# 1. 양식 만들기 (이미 report/report_template.md 에 있다)
python skill/scripts/make_template.py `
  --evidence report/vortioxetine_evidence.json `
  --output   report/report_template.md

# 2. Solar 에게 report/report_template.md 의 【작성: …】 48 개를 채운
#    전체 파일을 그대로 출력하게 하고, 받은 글을 파일로 저장한다.
#    Solar 는 저장소를 웹으로 읽으므로 파이썬을 돌리지도, 그림을 넣지도 못한다.

# 3. 검사하고 그림 11 장·표 10 개를 넣어 docx 를 만든다
python skill/scripts/finish_report.py <저장한.md>
```
