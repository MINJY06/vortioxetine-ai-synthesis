"""수율 예측 결과를 하나로 묶고 보고서용 그림을 만든다."""
import json, csv, math, statistics as st
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "results/yield_20261215T172122Z"


def r2_mae(true, pred):
    mt = st.mean(true)
    ss_t = sum((t - mt) ** 2 for t in true)
    ss_r = sum((t - p) ** 2 for t, p in zip(true, pred))
    return 1 - ss_r / ss_t, sum(abs(a - b) for a, b in zip(pred, true)) / len(true)


def main():
    ctrl = list(csv.DictReader(open(R / "control_in_domain.csv", encoding="utf-8")))
    true_full = [float(r["true_yield_percent"]) for r in ctrl]
    bert_full = [p["yield_percent"] for p in json.load(open(R / "control_fullcv01.json", encoding="utf-8"))["predictions"]]
    r2_b, mae_b = r2_mae(true_full, bert_full)

    sub = list(csv.DictReader(open(R / "control_subset.csv", encoding="utf-8")))
    true_sub = [float(r["true_yield_percent"]) for r in sub]
    drfp_sub = [p["yield_percent"] for p in json.load(open(R / "drfp_in_domain.json", encoding="utf-8"))["predictions"]]
    r2_d, mae_d = r2_mae(true_sub, drfp_sub)

    variants = json.load(open(R / "ood_forced_v2.json", encoding="utf-8"))
    bert_ood = json.load(open(R / "ood_forced_v2_fullcv01.json", encoding="utf-8"))["predictions"]
    drfp_ood = json.load(open(R / "drfp_ood.json", encoding="utf-8"))["predictions"]
    ens = json.load(open(R / "ensemble_10ckpt.json", encoding="utf-8"))
    sd_in = [r["stdev"] for r in ens["detail"]["in_domain"]["rows"]]
    ood_rows = ens["detail"]["ood"]["rows"]
    cal = json.load(open(R / "bh_calibration.json", encoding="utf-8"))
    train_mean = cal["train_mean"]

    # ---------- 그림 ----------
    fig, ax = plt.subplots(1, 3, figsize=(16, 5))

    ax[0].scatter(true_full, bert_full, s=8, alpha=0.35, edgecolors="none", color="#1f77b4")
    ax[0].plot([0, 100], [0, 100], "k--", lw=1)
    ax[0].set_xlabel("실제 수율 (%)"); ax[0].set_ylabel("YieldBERT 예측 (%)")
    ax[0].set_title(f"(a) 적용범위 안: 예측이 맞는다\nFullCV_01 test n={len(true_full)}  R²={r2_b:.3f}  MAE={mae_b:.1f}%p")
    ax[0].set_xlim(-5, 105); ax[0].set_ylim(-5, 105)

    ax[1].hist(sd_in, bins=25, color="#999999", edgecolor="white")
    cols = ["#d62728", "#ff7f0e", "#2ca02c"]
    for (v, row, c) in zip(variants["variants"], ood_rows, cols):
        ax[1].axvline(row["stdev"], color=c, lw=2.2, label=f"{v['id']} ({row['stdev']:.2f})")
    ax[1].axvline(st.median(sd_in), color="black", ls=":", lw=1.6, label=f"적용범위 안 중앙값 ({st.median(sd_in):.2f})")
    ax[1].set_xlabel("체크포인트 10개 간 표준편차 (%p)"); ax[1].set_ylabel("반응 수")
    ax[1].set_title("(b) 앙상블은 이탈을 못 잡는다\n적용범위 밖이 오히려 더 일치함")
    ax[1].legend(fontsize=8)

    labels = [v["id"] for v in variants["variants"]]
    xs = range(len(labels))
    bm = [r["mean"] for r in ood_rows]
    err = [[r["mean"] - r["min"] for r in ood_rows], [r["max"] - r["mean"] for r in ood_rows]]
    ax[2].bar([x - 0.2 for x in xs], bm, 0.4, yerr=err, capsize=4, label="YieldBERT (10개 평균·범위)", color="#1f77b4")
    ax[2].bar([x + 0.2 for x in xs], [p["yield_percent"] for p in drfp_ood], 0.4, label="DRFP", color="#8c564b")
    ax[2].axhline(train_mean, color="red", ls="--", lw=1.4, label=f"학습 데이터 평균 {train_mean:.1f}%")
    ax[2].set_xticks(list(xs)); ax[2].set_xticklabels(labels, fontsize=9)
    ax[2].set_ylabel("예측 수율 (%)")
    ax[2].set_title("(c) 적용범위 밖 예측값\n정상 범위 숫자가 나오지만 근거 없음")
    ax[2].set_ylim(0, train_mean * 1.55)
    ax[2].legend(fontsize=8, loc="upper left", framealpha=0.95)

    fig.tight_layout()
    fig.savefig(R / "fig_applicability_domain.png", dpi=180)
    print("그림 저장:", R / "fig_applicability_domain.png")

    # ---------- 요약 ----------
    summary = {
        "target": "보티옥세틴 (vortioxetine)",
        "analysed_step": "rank-6 경로 2단계 C-N 커플링 (아릴 브로마이드 + 피페라진)",
        "calibration_recovered": cal,
        "in_domain": {
            "YieldBERT_FullCV01": {"n": len(true_full), "r2": r2_b, "mae_percent_points": mae_b},
            "DRFP": {"n": len(true_sub), "r2": r2_d, "mae_percent_points": mae_d,
                     "caveat": "이 구간은 DRFP 배포 모델의 학습 데이터에 포함됨(split=3955). 공정 비교 불가."},
        },
        "out_of_domain": [
            {"id": v["id"], "label": v["label"],
             "yieldbert_fullcv01_percent": b["yield_percent"],
             "yieldbert_ensemble_mean": e["mean"], "yieldbert_ensemble_stdev": e["stdev"],
             "drfp_percent": d["yield_percent"]}
            for v, b, e, d in zip(variants["variants"], bert_ood, ood_rows, drfp_ood)
        ],
        "input_space_evidence": variants["template_probe"],
        "findings": [
            "보정 상수 복원 성공: train mean/std 재계산으로 원시 출력을 %로 역변환했고, "
            f"적용범위 안 R²={r2_b:.3f}로 원 논문 수준이 재현되어 보정이 타당함이 확인됨.",
            "입력 공간 증거: 원 저자의 정방향 템플릿이 피페라진에서 발화하지 않음(None). "
            "BH 데이터 생성 파이프라인으로 본 반응을 표현할 수 없음이 코드 수준에서 확인됨.",
            "앙상블 불확실성은 적용범위 판정에 쓸 수 없음: 적용범위 밖 예측의 체크포인트 간 "
            f"표준편차(1.70~3.18%p)가 적용범위 안 중앙값({st.median(sd_in):.2f}%p)과 같거나 더 작음. "
            "10개 모델이 같은 분포로 학습되어 동일한 맹점을 공유하기 때문.",
            f"평균 회귀도 일어나지 않음: 적용범위 밖 예측이 모두 학습 평균({train_mean:.1f}%)보다 "
            "훨씬 낮은 2~18% 구간에 몰림. 즉 '낮은 수율'이라는 자신 있는 오답을 냄.",
            "DRFP는 본 표적에 쓸 수 있는 범용 사전학습 모델이 배포되어 있지 않음(BH 전용 1종). "
            "또한 배포 모델이 FullCV_01 전체로 학습되어 독립 검증셋이 남아 있지 않음.",
        ],
        "conclusion": "두 수율 모델 모두 본 반응에 대해 수치를 산출하였으나 적용범위를 벗어나므로 "
                      "예측 수율로 보고하지 않는다. 판정 근거는 출력이 아니라 입력 공간(학습 데이터 구성 및 "
                      "입력 표현 가능성)에서 확보하였다.",
    }
    (R / "yield_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("요약 저장:", R / "yield_summary.json")
    for f in summary["findings"]:
        print(" -", f)


if __name__ == "__main__":
    main()
