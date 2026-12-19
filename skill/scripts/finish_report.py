# -*- coding: utf-8 -*-
"""Solar 가 글로 내놓은 양식을 받아 보고서를 끝낸다. 사람이 로컬에서 돌린다.

왜 이 스크립트가 있는가
-----------------------
Solar 는 저장소를 웹으로 읽기 때문에 파이썬을 돌릴 수도, 그림 파일을 문서에 넣을 수도
없다. 그래서 Solar 의 몫은 채운 양식을 **글로 내놓는 것**까지이고, 그 다음은 사람이
로컬에서 한 번 돌린다. 세 단계를 외우지 않게 한 줄로 묶었다.

    python skill/scripts/finish_report.py <Solar가 준 양식.md>

하는 일은 셋이다.
  1. 양식을 검사한다 (빈칸 50 개가 다 찼는지, 그림 줄 13 개가 그대로인지, 금지어가 없는지)
  2. 그림 13 장과 표 12 개를 넣어 docx 를 만든다
  3. 만든 docx 를 계약과 다시 대 본다

어느 하나라도 걸리면 무엇이 왜 틀렸는지 말하고 멈춘다. 반쯤 된 보고서를 내놓지 않는다.
"""
import argparse
import subprocess
import sys
from datetime import date
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL.parent

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass


def run(step, args):
    print("\n[%s]" % step)
    r = subprocess.run([sys.executable] + args, cwd=str(ROOT))
    if r.returncode != 0:
        print("\n%s 에서 멈췄다. 위에 적힌 이유를 고친 뒤 다시 돌린다." % step)
        sys.exit(r.returncode)


def main():
    ap = argparse.ArgumentParser(description="Solar 가 준 양식으로 보고서를 끝낸다")
    # 참고: ML_2026/deep_learning_final_project 는 인자 없이 `python build_report.py` 로
    # 돌아간다. 외울 것이 하나뿐이면 다른 길로 새지 않는다. 여기도 같게 맞춘다.
    ap.add_argument("filled", type=Path, nargs="?", default=ROOT / "work" / "filled.md",
                    help="채워 준 양식 마크다운 (기본값: work/filled.md)")
    ap.add_argument("--evidence", type=Path,
                    default=ROOT / "report" / "vortioxetine_evidence.json")
    ap.add_argument("--output-dir", type=Path, default=None,
                    help="기본값은 report/vortioxetine_<오늘날짜>")
    args = ap.parse_args()

    filled = args.filled.resolve()
    if not filled.is_file():
        sys.exit("양식 파일이 없다: %s\n"
                 "skill/report_template.md 를 복사해 【작성: …】 50 개를 채운 뒤 그 경로에 둔다."
                 % filled)
    out = args.output_dir or (ROOT / "report" /
                              ("vortioxetine_" + date.today().strftime("%Y%m%d")))

    print("양식   %s" % filled)
    print("근거   %s" % args.evidence)
    print("출력   %s" % out)

    run("1/2  검사하고 docx 를 만든다", [
        str(SKILL / "scripts" / "generate_report.py"),
        "--evidence", str(args.evidence),
        "--from-template", str(filled),
        "--output-dir", str(out)])

    run("2/2  만든 docx 를 계약과 대 본다", [
        str(SKILL / "scripts" / "verify_report.py"),
        "--evidence", str(args.evidence),
        "--docx", str(out / "report.docx")])

    print("\n끝났다: %s" % (out / "report.docx"))
    print("쪽수는 Word 로 열어 확인한다. 20 쪽을 넘으면 양식의 글을 줄인다.")


if __name__ == "__main__":
    main()
