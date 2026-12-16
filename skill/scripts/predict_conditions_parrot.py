"""Parrot 으로 반응 조건 예측. WSL Ubuntu 의 conda 환경 `parrot` 에서 돌린다.

ASKCOS 와의 차이: Parrot 은 온도를 내놓지 않는다. 촉매·용매·시약만 준다.
그래서 조건의 현실성 판정(끓는점 대조)은 ASKCOS 온도로만 할 수 있다.

Parrot 은 Linux 전용이라 Windows 에서 바로 import 할 수 없다. 그래서 이 스크립트는
wsl.exe 를 통해 `parrot` 환경의 inference.py 를 호출하고, 결과 CSV 를 읽어
다른 모델들과 같은 형식의 JSON 으로 정리한다.

사용:
  python skill/scripts/predict_conditions_parrot.py \
      --input skill/inputs/vortioxetine_reactions.txt \
      --output results/conditions_<실행ID>/parrot_conditions.json
"""
import argparse
import csv
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]   # 저장소 루트
SKILL = Path(__file__).resolve().parents[1]  # 스킬 폴더

# WSL 안에서 본 저장소 경로. Windows 의 D:\a\b 를 /mnt/d/a/b 로 바꾼다.
def to_wsl_path(p: Path) -> str:
    drive = p.drive.rstrip(":").lower()          # 'D:' -> 'd'
    rest = str(p)[len(p.drive):].replace("\\", "/").lstrip("/")
    return "/mnt/%s/%s" % (drive, rest)


WSL_ROOT = to_wsl_path(ROOT)
PARROT_DIR = "external/Parrot"
CONFIG = "configs/config_inference_use_uspto.yaml"
CONDA_SH = "~/miniforge3/etc/profile.d/conda.sh"
ENV = "parrot"


def wsl(command, timeout=1800):
    """WSL 의 conda 환경 안에서 명령 하나를 돌린다."""
    inner = f"source {CONDA_SH} && conda activate {ENV} && {command}"
    proc = subprocess.run(
        ["wsl.exe", "-d", "Ubuntu", "--", "bash", "-lc", inner],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout,
    )
    return proc


def parse_csv(path):
    """Parrot 출력 CSV 를 반응별로 묶는다.

    Parrot 은 한 반응의 top-1 행에만 rxn_smiles 를 적고 top-2 이후는 비워 둔다.
    그래서 빈 칸이 나오면 바로 앞 반응에 이어 붙인다.
    """
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    grouped, current = [], None
    for row in rows:
        smiles = (row.get("rxn_smiles") or "").strip()
        if smiles:
            current = {"reaction_smiles": smiles, "predictions": []}
            grouped.append(current)
        if current is None:
            continue
        current["predictions"].append({
            "rank": (row.get("top-k") or "").strip(),
            "catalyst": (row.get("catalyst1") or "").strip() or None,
            "solvent": (row.get("solvent1") or "").strip() or None,
            "solvent2": (row.get("solvent2") or "").strip() or None,
            "reagents": [x for x in [(row.get("reagent1") or "").strip(),
                                     (row.get("reagent2") or "").strip()] if x],
            "score": float(row["scores"]) if (row.get("scores") or "").strip() else None,
            "temperature_c": None,   # Parrot 은 온도를 내놓지 않는다
        })
    return grouped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True,
                    help="반응 SMILES 가 한 줄에 하나씩 든 txt")
    ap.add_argument("--output", required=True, help="결과 JSON 경로")
    ap.add_argument("--num-workers", type=int, default=2)
    ap.add_argument("--gpu", type=int, default=-1, help="-1 이면 CPU")
    args = ap.parse_args()

    out = Path(args.output)
    if out.exists():
        raise FileExistsError("기존 결과를 덮어쓰지 않음: %s" % out)
    src = Path(args.input).resolve()
    if not src.is_file():
        raise FileNotFoundError("입력 파일이 없다: %s" % src)

    rxns = [l.strip() for l in src.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not rxns:
        raise ValueError("입력에 반응이 하나도 없다: %s" % src)

    parrot_dir = ROOT / PARROT_DIR
    if not (parrot_dir / "inference.py").is_file():
        raise FileNotFoundError(
            "Parrot 소스가 없다: %s\nSETUP.md 의 Parrot 설치 절차를 먼저 따른다." % parrot_dir)

    started = datetime.now(timezone.utc)
    # 입력·출력은 Parrot 폴더 안에 두되, 실행마다 이름을 달리해 기존 파일을 건드리지 않는다.
    stamp = started.strftime("%Y%m%dT%H%M%SZ")
    rel_in = "test_files/_run_%s_in.txt" % stamp
    rel_out = "test_files/_run_%s_out.csv" % stamp
    (parrot_dir / rel_in).write_text("\n".join(rxns) + "\n", encoding="utf-8")

    cmd = (f"cd {WSL_ROOT}/{PARROT_DIR} && python inference.py --gpu {args.gpu} "
           f"--config_path {CONFIG} --input_path {rel_in} "
           f"--output_path {rel_out} --num_workers {args.num_workers}")
    print("WSL(%s) 에서 Parrot 실행 중, 반응 %d건..." % (ENV, len(rxns)))
    proc = wsl(cmd)
    elapsed = (datetime.now(timezone.utc) - started).total_seconds()

    csv_path = parrot_dir / rel_out
    manifest = {
        "model": "Parrot",
        "source": "wangxr0526/Parrot",
        "checkpoint": "Parrot_train_in_USPTO_Condition_enhance",
        "config": CONFIG,
        "run_via": "wsl.exe -d Ubuntu / conda env '%s'" % ENV,
        "started_utc": started.isoformat(),
        "elapsed_seconds": round(elapsed, 1),
        "input_file": str(src.relative_to(ROOT)) if src.is_relative_to(ROOT) else str(src),
        "n_reactions": len(rxns),
        "returncode": proc.returncode,
        "note": ("Parrot 은 온도를 예측하지 않는다. temperature_c 는 전부 null 이며, "
                 "모델이 내놓지 않았다는 뜻이지 온도가 상온이라는 뜻이 아니다."),
    }

    if proc.returncode != 0 or not csv_path.is_file():
        # 실패도 숨기지 않고 남긴다. Synthex 실패를 기록한 것과 같은 방식이다.
        manifest["status"] = "failed"
        manifest["stderr_tail"] = (proc.stderr or "")[-1500:]
        manifest["stdout_tail"] = (proc.stdout or "")[-500:]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"manifest": manifest, "results": []},
                                  ensure_ascii=False, indent=2), encoding="utf-8")
        print("Parrot 실패 (returncode %s). 기록만 남겼다 -> %s" % (proc.returncode, out), file=sys.stderr)
        sys.exit(1)

    results = parse_csv(csv_path)
    manifest["status"] = "ok"
    manifest["raw_csv"] = str(csv_path.relative_to(ROOT))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"manifest": manifest, "results": results},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    # 사람이 바로 읽을 수 있게 CSV 도 같이 둔다
    (out.parent / (out.stem + ".csv")).write_bytes(csv_path.read_bytes())

    print("Parrot: 반응 %d건, %.1f초 -> %s" % (len(results), elapsed, out))
    for r in results:
        top = r["predictions"][0] if r["predictions"] else None
        if top:
            bits = [x for x in [top["catalyst"], top["solvent"]] + top["reagents"] if x]
            print("   top-1: %s  (점수 %s)" % (" / ".join(bits) or "미제공", top["score"]))


if __name__ == "__main__":
    main()
