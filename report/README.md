# report/

이 폴더에는 **보티옥세틴(vortioxetine)** 최종 보고서가 들어간다.

## 현재 상태

최종 보고서는 아직 생성 전이다. 보고서 본문은 과제 규정에 따라 **Solar Pro 4가 작성**하며,
사람이 보고서를 손으로 고치지 않는다. 품질 조정이 필요하면 `skill/SKILL.md`의 프롬프트를
고친 뒤 재생성한다.

## 생성 방법

```
python skill/scripts/generate_report.py
```

실행 전 `.env`에 아래 값이 있어야 한다 (키 값은 저장소에 포함하지 않는다).

```
UPSTAGE_API_KEY=<발급받은 키>
UPSTAGE_BASE_URL=https://factchat-cloud.mindlogic.ai/v1/gateway
SOLAR_MODEL=solar-pro4
```

`skill/scripts/generate_report.py`는 모델이 `solar-pro4`가 아니면 실행을 거부한다.

## 보고서에 들어가는 그림

`figures/` 폴더에 있다.

| 파일 | 내용 |
|---|---|
| `fig_route_tree.png` | 역합성 경로 트리 (AiZynthFinder rank 6, 분기 포함) |
| `fig_route_forward.png` | 정방향 2단계 합성 흐름 + 단계별 예측 조건 + 수율 판정 |
| `fig_mech_step1_CS.png` | 1단계 C–S 커플링 메커니즘 (Cu 촉매 사이클, 전자 이동) |
| `fig_mech_step2_CN.png` | 2단계 C–N 커플링 메커니즘 (Pd 촉매 사이클, 전자 이동) |
| `fig_electron_sites.png` | MOPAC PM7 부분전하로 본 반응 자리 |
| `fig_amine_scope.png` | 수율 모델의 적용범위 — 학습한 아민 vs 필요한 아민 |
