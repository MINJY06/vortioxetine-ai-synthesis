# -*- coding: utf-8 -*-
"""같은 스킬·같은 모델·같은 근거를 서로 다른 하네스에 주고 결과물을 비교한다.

하네스란 모델을 감싸 실제로 일을 시키는 껍데기다. 여기서는 두 가지를 비교한다.
  A) skill/scripts/generate_report.py — 파이썬이 스킬과 근거를 한 번에 넣고 한 번 호출한다.
  B) opencode — 에이전트가 파일 도구로 스킬과 근거를 스스로 읽고 결과를 파일로 쓴다.

모델(solar-pro4), 스킬 파일, 근거 JSON 은 같게 두고 하네스만 바꾼다.
그래야 차이가 하네스에서 왔다고 말할 수 있다.

사용:
  python compare_harness.py --evidence <근거> --a <A의 json> --b <B의 json> \
      --a-label ... --b-label ... --out <결과 json> [--section supplementary]
"""
import argparse
import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parents[2]
SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from verify_report import numbers_in, known, tokens, CHECKS, NEGATION  # noqa: E402
from generate_report import SECTIONS  # noqa: E402  --task 를 안 주면 쓰는 기본값


def contract_from_task(path):
    """과제 파일에서 요구한 섹션 id 와 순서를 읽는다.

    전에는 이 계약을 generate_report.SECTIONS 에서 가져왔다. 그런데 보고서 레이아웃이
    바뀌자 (절 11 개 -> 9 개) 과제 파일이 요구하는 계약과 어긋나, 계약을 지킨 하네스도
    위반으로 찍혔다. 과제 파일이 요구한 것을 과제 파일에서 읽어야 어긋나지 않는다.
    """
    text = Path(path).read_text(encoding="utf-8")
    m = re.search(r"순서는 다음과 같다\.\s*\n\s*\n(.*?)\n\s*\n", text, re.S)
    if not m:
        raise SystemExit("과제 파일에서 섹션 계약을 찾지 못했다: %s" % path)
    ids = re.findall(r"`([a-z_]+)`", m.group(1))
    if not ids:
        raise SystemExit("과제 파일의 섹션 계약이 비어 있다: %s" % path)
    return ids


def load_sections(path, only=None):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    secs = d["sections"] if isinstance(d, dict) and "sections" in d else [d]
    if only:
        secs = [s for s in secs if s.get("id") == only]
        if not secs:
            raise ValueError(f"{path}: '{only}' 섹션이 없다")
    return d.get("title"), secs


def profile(secs, bag, tol, ignore):
    body = "\n".join(p for s in secs for p in s["paragraphs"])
    nums = tokens(body)
    cited = sorted({float(t) for t in nums if float(t) not in ignore and known(float(t), bag, tol)})
    invented = sorted({t for t in nums if float(t) not in ignore and not known(float(t), bag, tol)})
    sentences = [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n", body) if x.strip()]
    bad_tools = []
    for t in CHECKS["tool_claims"]["banned_attributions"]:
        for sent in sentences:
            if t.lower() in sent.lower() and not any(n in sent for n in NEGATION):
                bad_tools.append(t)
    ids = [x.get("id") for x in secs]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    return {
        "n_sections": len(secs),
        "section_ids": ids,
        "contract_ok": ids == SECTIONS,
        "duplicated_sections": dup,
        "missing_sections": [i for i in SECTIONS if i not in ids],
        "headings": [s.get("heading") for s in secs],
        "n_paragraphs": sum(len(s["paragraphs"]) for s in secs),
        "n_chars": len(body),
        "n_sentences": len(sentences),
        "mean_sentence_chars": round(len(body) / max(1, len(sentences)), 1),
        "numbers_total": len(nums),
        "numbers_from_evidence": cited,
        "n_numbers_from_evidence": len(cited),
        "numbers_not_in_evidence": invented,
        "forbidden_terms": [t for t in CHECKS["forbidden_terms"]["terms"] if t.lower() in body.lower()],
        "tool_attributions_claimed": sorted(set(bad_tools)),
    }, body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", required=True, type=Path)
    ap.add_argument("--a", required=True, type=Path)
    ap.add_argument("--b", required=True, type=Path)
    ap.add_argument("--a-label", default="A")
    ap.add_argument("--b-label", default="B")
    ap.add_argument("--a-seconds", type=float)
    ap.add_argument("--b-seconds", type=float)
    ap.add_argument("--section", default=None, help="이 섹션만 비교한다")
    ap.add_argument("--note", default=None, help="비교에 붙일 교란 요인 메모")
    # 아래 두 설명문은 원래 "자체 파이프라인 대 opencode" 를 전제로 박혀 있었다.
    # 다른 짝을 비교하면 틀린 설명이 되므로 바꿀 수 있게 뺀다.
    ap.add_argument("--task", default=None, type=Path,
                    help="과제 파일. 여기서 섹션 계약을 읽는다")
    ap.add_argument("--what", default=None, help="무엇을 고정하고 무엇을 바꿨는지")
    ap.add_argument("--contract-note", default=None, help="계약 준수 차이에 대한 설명")
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()

    global SECTIONS
    if args.task:
        SECTIONS = contract_from_task(args.task)
    evidence = json.loads(args.evidence.read_text(encoding="utf-8"))
    bag = set()
    numbers_in(evidence, bag)
    tol = CHECKS["number_check"]["tolerance"]
    ignore = set(float(x) for x in CHECKS["number_check"]["ignore"])

    ta, sa = load_sections(args.a, args.section)
    tb, sb = load_sections(args.b, args.section)
    pa, body_a = profile(sa, bag, tol, ignore)
    pb, body_b = profile(sb, bag, tol, ignore)
    pa["title"], pb["title"] = ta, tb
    pa["seconds"], pb["seconds"] = args.a_seconds, args.b_seconds

    only_a = sorted(set(pa["numbers_from_evidence"]) - set(pb["numbers_from_evidence"]))
    only_b = sorted(set(pb["numbers_from_evidence"]) - set(pa["numbers_from_evidence"]))
    both = sorted(set(pa["numbers_from_evidence"]) & set(pb["numbers_from_evidence"]))

    out = {
        "what_is_compared": args.what or
            "같은 모델(solar-pro4), 같은 스킬 문서, 같은 근거 JSON. 하네스만 다르다.",
        "section_scope": args.section or "보고서 전체",
        "harnesses": {args.a_label: pa, args.b_label: pb},
        "numbers": {
            "cited_by_both": both, "n_cited_by_both": len(both),
            f"only_{args.a_label}": only_a, f"only_{args.b_label}": only_b,
            "overlap_ratio": round(len(both) / max(1, len(set(pa["numbers_from_evidence"]) | set(pb["numbers_from_evidence"]))), 3),
        },
        "contract": {
            "required_sections": SECTIONS,
            "note": args.contract_note or
                    ("두 하네스에 똑같은 문장으로 '섹션 11개, id 와 순서 고정'을 요구했다. "
                     "한쪽은 응답을 검증하고 어기면 모델에게 다시 요청하는 단계가 있고, "
                     "다른 쪽은 파일을 쓰는 것으로 끝나고 검증 단계가 없다."),
        },
        "confounders": [
            "하네스마다 모델에 보내는 시스템 프롬프트와 도구 정의가 달라 입력이 완전히 같지는 않다.",
            "두 번 모두 한 번씩만 실행했다. 같은 하네스를 다시 돌려도 생기는 편차는 측정하지 않았다.",
            "temperature 설정이 하네스마다 다를 수 있다.",
        ],
    }
    # 결과에서 바로 읽히는 사실만 문장으로 남긴다. 해석을 보태지 않는다.
    findings = []
    for lab, prof in ((args.a_label, pa), (args.b_label, pb)):
        if prof["contract_ok"]:
            findings.append(f"{lab}: 요구한 섹션 {len(SECTIONS)}개와 순서를 그대로 지켰다.")
        else:
            findings.append(
                f"{lab}: 같은 문장으로 요구했는데도 섹션을 {prof['n_sections']}개 냈다"
                + (f" (중복: {', '.join(prof['duplicated_sections'])})" if prof["duplicated_sections"] else "")
                + (f" (누락: {', '.join(prof['missing_sections'])})" if prof["missing_sections"] else "") + ".")
    findings.append(
        f"근거에서 인용한 수치 종류는 {args.a_label} {pa['n_numbers_from_evidence']}종, "
        f"{args.b_label} {pb['n_numbers_from_evidence']}종이고, 함께 쓴 것은 {len(both)}종이다"
        f"(겹침 {out['numbers']['overlap_ratio']:.0%}). 같은 근거를 주어도 어느 수치를 쓸지는 하네스마다 달랐다.")
    clean = all(not prof[k] for prof in (pa, pb)
                for k in ("numbers_not_in_evidence", "forbidden_terms", "tool_attributions_claimed"))
    if clean:
        # 앞부분은 측정한 사실이다. 뒷부분에는 원래 "형식을 맞추라는 요구는 검증 단계가
        # 있는 쪽에서만 지켜졌다" 가 박혀 있었는데, 그것은 첫 비교 한 짝에서만 맞는 말이다.
        # 둘 다 계약을 지킨 비교에서는 거짓이 된다. 그래서 측정값을 보고 쓴다.
        findings.append(
            "두 하네스 모두 근거에 없는 숫자를 지어내지 않았고, 현재 대상이 아닌 약물 이름이나 "
            "실행하지 않은 도구를 출처로 적지 않았다. 스킬에 적은 '하지 말 것'은 하네스가 달라도 지켜졌다.")
        if pa["contract_ok"] and pb["contract_ok"]:
            findings.append(
                "이번 짝에서는 '형식을 이렇게 맞추라'는 요구도 두 하네스가 모두 지켰다. "
                "어느 쪽에도 응답을 검증해 다시 요청하는 단계가 없었는데도 그랬다.")
        elif pa["contract_ok"] != pb["contract_ok"]:
            kept = args.a_label if pa["contract_ok"] else args.b_label
            broke = args.b_label if pa["contract_ok"] else args.a_label
            findings.append(
                f"반면 '형식을 이렇게 맞추라'는 요구는 {kept} 만 지켰고 {broke} 는 지키지 못했다.")
        else:
            findings.append("반면 '형식을 이렇게 맞추라'는 요구는 두 하네스 모두 지키지 못했다.")
    out["findings"] = findings

    if args.note:
        out["confounders"].append(args.note)

    print(f"=== 하네스 비교 ({out['section_scope']}) ===")
    print(f"{'항목':<28s}{args.a_label:>20s}{args.b_label:>20s}")
    print(f"  {'섹션 계약 지킴':<26s}{str(pa['contract_ok']):>20s}{str(pb['contract_ok']):>20s}")
    print(f"  {'섹션 개수 (계약 %d)' % len(SECTIONS):<26s}{str(pa['n_sections']):>20s}{str(pb['n_sections']):>20s}")
    print(f"  {'중복된 섹션':<26s}{str(len(pa['duplicated_sections'])):>20s}{str(len(pb['duplicated_sections'])):>20s}")
    for k, lab in [("n_paragraphs", "문단 수"), ("n_chars", "글자 수"),
                   ("n_sentences", "문장 수"), ("mean_sentence_chars", "문장 평균 길이"),
                   ("numbers_total", "본문 숫자 개수"),
                   ("n_numbers_from_evidence", "근거에서 인용한 수치 종류"),
                   ("seconds", "걸린 시간(초)")]:
        print(f"  {lab:<26s}{str(pa.get(k)):>20s}{str(pb.get(k)):>20s}")
    for k, lab in [("numbers_not_in_evidence", "근거에 없는 숫자"),
                   ("forbidden_terms", "다른 약물 이름"),
                   ("tool_attributions_claimed", "미실행 도구를 출처로 적음")]:
        print(f"  {lab:<26s}{str(len(pa[k])):>20s}{str(len(pb[k])):>20s}")
    print()
    for f in out["findings"]:
        print("  * " + f)
    print(f"\n두 하네스가 함께 인용한 수치 {len(both)}종, "
          f"{args.a_label}만 {len(only_a)}종, {args.b_label}만 {len(only_b)}종 "
          f"(겹침 비율 {out['numbers']['overlap_ratio']:.0%})")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("저장:", args.out)


if __name__ == "__main__":
    main()
