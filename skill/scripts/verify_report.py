# -*- coding: utf-8 -*-
"""생성된 보고서를 근거 데이터와 대조해 검사한다.

사람이 보고서 본문을 고치지 않는다는 규칙 때문에, 문제가 있으면 스킬이나 프롬프트를 고쳐
다시 생성해야 한다. 그 판단을 하려면 무엇이 잘못됐는지 먼저 기계로 찾아야 한다.

검사 항목:
  1. 섹션 개수·id·순서가 계약대로인가
  2. 본문의 숫자가 전부 근거 데이터에 있는가 (반올림 허용)
  3. 현재 대상이 아닌 약물 이름이 섞였는가
  4. 실행하지 않은 도구를 결과의 출처로 적었는가
  5. docx 의 제목·표·그림 개수
  6. 쪽수 (Word 가 설치돼 있으면)

사용:
  python verify_report.py --report <폴더> --evidence <근거 json>
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parents[2]
SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from generate_report import SECTIONS  # noqa: E402  계약을 한 곳에서만 정의한다

CHECKS = json.loads((SKILL / "configs/report_checks.json").read_text(encoding="utf-8"))
NUM = re.compile(r"(?<![A-Za-z0-9])-?\d+(?:,\d{3})*(?:\.\d+)?")
URL = re.compile(r"https?://\S+|[\w.-]+/[\w./-]+")   # 주소·경로 안의 숫자는 본문 수치가 아니다
# 도구 이름이 '쓰지 않았다'는 뜻으로 나오면 문제가 아니다
NEGATION = ("미설치", "아니다", "아니라", "아님", "사용하지", "쓰지 않", "설치되어 있지",
            "출력이 아", "결과가 아", "없이", "대신", "못했", "못한", "못해", "못하",
            "등록돼 있지", "등록되어 있지", "돌리지", "실행하지", "않아", "않았",
            "않는다", "않고", "제외", "만 근거로", "보고하지")


def strip_urls(text):
    return URL.sub(" ", text)


# 부호를 글자로 적은 것도 부호로 읽는다. Solar 가 "마이너스 0.533" 이라고 쓰면
# 예전에는 0.533 으로 읽혀 근거의 -0.533 과 맞지 않았고, 값이 맞는데도 "근거에 없는
# 숫자" 로 반려됐다. 유니코드 빼기표(U+2212)도 보통 빼기표로 바꾼다.
MINUS_WORD = re.compile(r"(?:마이너스|음의)\s*(?=\d)")


def normalize_signs(text):
    return MINUS_WORD.sub("-", text.replace("\u2212", "-"))


def tokens(text):
    """본문에서 수치만 뽑는다. 천 단위 쉼표는 붙여 읽고, 글자로 적은 부호도 읽는다."""
    return [t.replace(",", "") for t in NUM.findall(normalize_signs(strip_urls(text)))]
PAGE_LIMIT = 20


def numbers_in(obj, bag):
    """근거 데이터 안의 모든 수를 긁어모은다. 문자열 안에 적힌 수도 포함한다."""
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        bag.add(float(obj))
    elif isinstance(obj, str):
        for m in NUM.findall(obj):
            bag.add(float(m.replace(",", "")))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            numbers_in(k, bag)
            numbers_in(v, bag)
    elif isinstance(obj, list):
        for v in obj:
            numbers_in(v, bag)


def known(value, bag, tol):
    """근거에 있는 수인가. 보고서가 반올림해 적는 경우를 허용한다."""
    for b in bag:
        if abs(b - value) <= tol:
            return True
        # 근거의 긴 소수를 보고서가 줄여 적은 경우
        for nd in range(0, 5):
            if round(b, nd) == value:
                return True
        # 근거는 분율(0.2583)인데 보고서는 백분율(26%)로 적은 경우
        for nd in range(0, 4):
            if round(b * 100, nd) == value:
                return True
    return False


KFONT_HANGUL = "\ub9d1\uc740 \uace0\ub515"

def docx_stats(path):
    from docx import Document
    d = Document(str(path))
    heads = [p.text.strip() for p in d.paragraphs if p.style.name.startswith("Heading")]
    return {"headings": heads, "n_headings": len(heads),
            "n_tables": len(d.tables), "n_inline_images": len(d.inline_shapes),
            "n_paragraphs": len([p for p in d.paragraphs if p.text.strip()])}


def page_count(path):
    """Word 가 있으면 실제 쪽수를 센다. 없으면 None."""
    ps = (
        "$w=New-Object -ComObject Word.Application; $w.Visible=$false; "
        f"$d=$w.Documents.Open('{path}',$false,$true); "
        "$p=$d.ComputeStatistics(2); $n=$d.ComputeStatistics(0); "
        "$d.Close($false); $w.Quit(); Write-Output \"$p $n\""
    )
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                           capture_output=True, text=True, timeout=240)
        a, b = r.stdout.split()
        return int(a), int(b)
    except Exception:
        return None, None


# 모델이 보고서 대신 "시스템 설명서" 를 내는 실패가 있었다. 15 쪽짜리 PDF 의 1 절이
# 「프로젝트 개요 / 제출물 구성 / skill\u002f 폴더 내용」 이었다. 스킬 문서를 요약한 것이다.
# 분석 보고서에는 나올 이유가 없는 말들을 적어 둔다.
SYSTEM_MANUAL_WORDS = (
    "제출물 구성", "스킬 폴더", "폴더 내용", "프로젝트 폴더는",
    "SKILL.md", "generate_report.py", "build_evidence", "results/",
    "보고서 생성 시스템", "자동화된 보고서",
    # 3 번째 사고(2026-12-18): 이 저장소를 설명하는 "검토 보고서" 를 냈다.
    # "커밋" 과 "저장소" 는 쓰지 않는다. 정상 보고서의 재현 정보가 AiZynthFinder 의
    # 커밋 해시를 적기 때문이다. 설명서에만 나오는 말로만 고른다.
    "검토 보고서", "스킬 폴더 구성", "핵심 설계 원칙",
    "생성 이력", "미완료 항목", "반복된 오류",
)


def _pdf_report(path):
    """모델이 PDF 로 낸 경우. 쪽수·이미지 수·본문을 보고 같은 잣대로 잰다."""
    import pypdfium2 as pdfium
    import pypdfium2.raw as raw
    import report_layout as L

    doc = pdfium.PdfDocument(str(path))
    want_fig = len([b for sid in L.SECTIONS for b in L.LAYOUT[sid] if b[0] == "fig"])
    got_fig = sum(1 for pg in doc for ob in pg.get_objects()
                  if ob.type == raw.FPDF_PAGEOBJ_IMAGE)
    text = "\n".join(pg.get_textpage().get_text_range() for pg in doc)

    print("파일 %s" % path)
    print("  %d 쪽, 이미지 %d 개 (계약 그림 %d 장)" % (len(doc), got_fig, want_fig))

    bad = []
    if got_fig == 0:
        bad.append("이미지가 0 개다. 모델이 파일을 직접 만들고 그림을 건너뛴 것이다. "
                   "generate_report.py 로 다시 낸다")
    elif got_fig != want_fig:
        bad.append("이미지가 %d 개다. 계약은 그림 %d 장이다" % (got_fig, want_fig))
    bad += _content_faults(text)
    return _verdict(bad)


def _content_faults(text):
    """본문 글만 보고 잡을 수 있는 것들. docx 와 pdf 가 함께 쓴다."""
    import re
    import report_layout as L

    bad = []
    m = re.search(r"(생략되었|삽입되어야|넣어야 한다|텍스트 버전)", text)
    if m:
        line = next((ln.strip() for ln in text.splitlines() if m.group(1) in ln), m.group(1))
        bad.append("본문에 그림을 미루는 문구가 있다: %s" % line[:70])

    hits = [w for w in SYSTEM_MANUAL_WORDS if w in text]
    if hits:
        bad.append("보고서가 아니라 시스템 설명서다. 스킬 문서를 요약한 흔적: %s. "
                   "보고서는 약물의 분석 결과를 쓰는 것이지 이 프로젝트를 소개하는 글이 "
                   "아니다" % ", ".join(hits[:4]))

    ev = _EVIDENCE_CACHE.get("ev") or {}
    banned = [p for p in L.rules_from(ev)["forbidden_phrases"] if p in text]
    if banned:
        bad.append("되돌린 주장이나 금지된 표현이 있다: %s" % ", ".join(banned[:4]))
    return bad


def _verdict(bad):
    print()
    if bad:
        print("실패")
        for b in bad:
            print("  - " + b)
        return 1
    print("통과")
    return 0


_EVIDENCE_CACHE = {}


def check_standalone_docx(path, evidence_path):
    """아무 docx/pdf 나 레이아웃 계약과 대 본다.

    generate_report.py 를 거치지 않고 모델이 직접 만든 파일을 잡으려고 둔다. 그런 파일은
    report.json 이 없어 평소 검사를 통과할 기회조차 없고, 그래서 아무도 안 본 채로 제출될
    수 있다. 그림이 0 장인 docx 가 그 경우였고, 두 번째는 15 쪽짜리 PDF 시스템 설명서였다.
    """
    import json as _json
    if evidence_path and Path(evidence_path).exists():
        _EVIDENCE_CACHE["ev"] = _json.loads(Path(evidence_path).read_text(encoding="utf-8"))
    if str(path).lower().endswith(".pdf"):
        return _pdf_report(path)

    from docx import Document
    from docx.oxml.ns import qn
    import report_layout as L

    d = Document(str(path))
    want_fig = len(L.FIGURE_ORDER) if hasattr(L, "FIGURE_ORDER") else \
        len([b for sid in L.SECTIONS for b in L.LAYOUT[sid] if b[0] == "fig"])
    want_tbl = len([b for sid in L.SECTIONS for b in L.LAYOUT[sid] if b[0] == "table"])
    got_fig, got_tbl = len(d.inline_shapes), len(d.tables)

    rpr = d.styles["Normal"].element.rPr
    font = rpr.rFonts.get(qn("w:eastAsia")) if rpr is not None and rpr.rFonts is not None else None
    size = d.styles["Normal"].font.size
    size_pt = size.pt if size is not None else None

    print("파일 %s" % path)
    print("  그림 %d 장 (계약 %d)" % (got_fig, want_fig))
    print("  표   %d 개 (계약 %d)" % (got_tbl, want_tbl))
    print("  본문 글꼴 %s / %s pt" % (font or "지정 없음", size_pt))

    bad = []
    if got_fig == 0:
        bad.append("그림이 0 장이다. 모델이 docx 를 직접 만들고 그림을 건너뛴 것이다. "
                   "'텍스트 버전' 은 결과물이 아니다. generate_report.py 로 다시 낸다")
    elif got_fig != want_fig:
        bad.append("그림이 %d 장뿐이다. 계약은 %d 장이다" % (got_fig, want_fig))
    if got_tbl != want_tbl:
        bad.append("표가 %d 개다. 계약은 %d 개다" % (got_tbl, want_tbl))
    if font != KFONT_HANGUL:
        bad.append("본문 한글 글꼴이 %s 다. %s 여야 한다" % (font or "지정 없음", KFONT_HANGUL))

    body = "\n".join(p.text for p in d.paragraphs)
    body += "\n" + "\n".join(c.text for t in d.tables for r in t.rows for c in r.cells)
    bad += _content_faults(body)
    return _verdict(bad)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", type=Path, help="보고서 출력 폴더")
    ap.add_argument("--evidence", type=Path)
    ap.add_argument("--docx", type=Path,
                    help="report.json 없이 docx 하나만 레이아웃 계약과 대 본다")
    ap.add_argument("--skip-pages", action="store_true")
    args = ap.parse_args()

    if args.docx:
        sys.exit(check_standalone_docx(args.docx, args.evidence))
    if not args.report or not args.evidence:
        ap.error("--report 와 --evidence 가 필요하다 (또는 --docx 하나)")

    rep_dir = args.report if args.report.is_absolute() else ROOT / args.report
    ev_path = args.evidence if args.evidence.is_absolute() else ROOT / args.evidence
    report = json.loads((rep_dir / "report.json").read_text(encoding="utf-8"))
    evidence = json.loads(ev_path.read_text(encoding="utf-8"))

    problems, result = [], {}

    # 1. 섹션 계약
    ids = [s["id"] for s in report["sections"]]
    result["sections_ok"] = ids == SECTIONS
    result["section_ids"] = ids
    if not result["sections_ok"]:
        problems.append(f"섹션 계약 불일치: {ids}")

    body = "\n".join(p for s in report["sections"] for p in s["paragraphs"])
    result["n_chars"] = len(body)
    result["n_paragraphs"] = sum(len(s["paragraphs"]) for s in report["sections"])

    # 2. 숫자 대조
    bag = set()
    numbers_in(evidence, bag)
    tol = CHECKS["number_check"]["tolerance"]
    ignore = set(float(x) for x in CHECKS["number_check"]["ignore"])
    unmatched = []
    body_nums = tokens(body)
    for tok in body_nums:
        v = float(tok)
        if v in ignore or known(v, bag, tol):
            continue
        unmatched.append(tok)
    result["numbers_checked"] = len(body_nums)
    result["numbers_not_in_evidence"] = sorted(set(unmatched))
    if unmatched:
        problems.append(f"근거에 없는 숫자 {len(set(unmatched))}종: {sorted(set(unmatched))[:12]}")

    sentences = re.split(r"(?<=[.!?])\s+|\n", body)

    # 3. 다른 약물 이름. 단 '그 약물 결과를 끌어다 쓰지 않았다'고 밝히는 문장은
    #    오히려 있어야 할 문장이므로 문제로 보지 않는다.
    hits, drug_disclaimed = [], []
    paragraphs = [p for sec in report["sections"] for p in sec["paragraphs"]]
    for t in CHECKS["forbidden_terms"]["terms"]:
        for para in paragraphs:
            if t.lower() not in para.lower():
                continue
            (drug_disclaimed if any(n in para for n in NEGATION) else hits).append(
                "%s :: %s" % (t, para.strip()[:180]))
    result["forbidden_terms_found"] = hits
    result["forbidden_terms_disclaimed"] = drug_disclaimed
    if hits:
        problems.append(f"현재 대상이 아닌 이름: {hits}")

    # 4. 실행하지 않은 도구를 결과의 출처로 적었는가.
    #    '쓰지 않았다'고 밝히는 문장은 오히려 있어야 할 문장이므로 문제로 보지 않는다.
    bad_tools, disclaimed = [], []
    for t in CHECKS["tool_claims"]["banned_attributions"]:
        for sent in sentences:
            if t.lower() not in sent.lower():
                continue
            if any(n in sent for n in NEGATION):
                disclaimed.append(t)
            else:
                bad_tools.append(f"{t} :: {sent.strip()[:120]}")
    result["tool_attributions_claimed"] = bad_tools
    result["tool_attributions_disclaimed"] = sorted(set(disclaimed))
    if bad_tools:
        problems.append(f"실행하지 않은 도구를 출처로 적었다: {bad_tools}")

    # 5~6. docx
    docx = rep_dir / "report.docx"
    if docx.is_file():
        result["docx"] = docx_stats(docx)
        n_fig = len(evidence.get("figures") or {})
        if result["docx"]["n_inline_images"] < n_fig:
            problems.append(f"그림 {n_fig}장 중 {result['docx']['n_inline_images']}장만 들어갔다")
        # 뼈대가 정한 표 수와 절 제목이 그대로 나왔는지 본다.
        import report_layout as _L
        want_tbl = sum(1 for sid in _L.SECTIONS for b in _L.LAYOUT[sid] if b[0] == "table")
        if result["docx"]["n_tables"] != want_tbl:
            problems.append(f"표가 {want_tbl}개여야 하는데 {result['docx']['n_tables']}개다")
        want_heads = [_L.HEADINGS[sid] for sid in _L.SECTIONS] + [_L.HEADINGS["references"]]
        missing = [h for h in want_heads if h not in result["docx"]["headings"]]
        if missing:
            problems.append("절 제목이 빠졌다: " + ", ".join(missing))
        # 번호가 1 부터 끊김 없이 이어지는지 본다.
        import re as _re
        body = "\n".join(p.text for p in __import__("docx").Document(str(docx)).paragraphs)
        for label in ("그림", "표"):
            got = [int(n) for n in _re.findall(label + r" (\d+)\.", body)]
            if got != list(range(1, len(got) + 1)):
                problems.append(f"{label} 번호가 이어지지 않는다: {got}")
        # 계산으로 바로잡은 결론이 되살아나지 않았는지 본다.
        for phrase in _L.rules_from(evidence)["forbidden_phrases"]:
            if phrase in body:
                problems.append(f"철회한 서술이 다시 들어갔다: {phrase}")
        if not args.skip_pages:
            pages, words = page_count(docx.resolve())
            result["pages"], result["words"] = pages, words
            if pages and pages > PAGE_LIMIT:
                problems.append(f"쪽수 {pages}쪽 — 제한 {PAGE_LIMIT}쪽 초과")
    else:
        problems.append("report.docx 가 없다")

    result["problems"] = problems
    result["passed"] = not problems

    print(f"=== 검사: {rep_dir.name} ===")
    print(f"섹션 {len(ids)}개 계약 일치: {result['sections_ok']}")
    print(f"본문 {result['n_chars']}자 / 문단 {result['n_paragraphs']}개")
    print(f"숫자 {result['numbers_checked']}개 검사, 근거에 없는 것 {len(result['numbers_not_in_evidence'])}종")
    print(f"다른 약물 이름 {len(hits)}건 / 미실행 도구를 출처로 적음 {len(bad_tools)}건 "
          f"(쓰지 않았다고 밝힌 언급 {len(result['tool_attributions_disclaimed'])}종은 정상)")
    if "docx" in result:
        d = result["docx"]
        print(f"docx: 제목 {d['n_headings']}개, 표 {d['n_tables']}개, 그림 {d['n_inline_images']}장")
        if result.get("pages"):
            print(f"쪽수 {result['pages']}쪽 / 낱말 {result['words']}개 (제한 {PAGE_LIMIT}쪽)")
    print("통과" if result["passed"] else "문제 %d건:" % len(problems))
    for p in problems:
        print("  -", p)

    (rep_dir / "verification.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print("저장:", rep_dir / "verification.json")

    # 검사 결과를 매니페스트에도 돌려 쓴다.
    #
    # 왜 필요한가: generate_report.py 는 page_count_verified 와 layout_verified 를
    # False 로 적어 두고 다시 건드리지 않는다. 쪽수와 레이아웃을 재는 것은 이 파일의
    # 몫이기 때문이다. 그런데 이쪽은 결과를 verification.json 에만 썼다. 그래서 검사를
    # 통과해도 매니페스트는 영원히 "미검증" 으로 남았고, 매니페스트만 열어 본 사람이
    # 보고서가 검증되지 않았다고 읽었다. 두 파일이 서로를 모르던 것이 원인이다.
    man_path = rep_dir / "generation_manifest.json"
    if man_path.is_file():
        man = json.loads(man_path.read_text(encoding="utf-8"))
        man["layout_verified"] = result["passed"]
        man["page_count_verified"] = bool(result.get("pages"))
        man["verified_pages"] = result.get("pages")
        man["verified_utc"] = datetime.now(timezone.utc).isoformat()
        man["verified_by"] = "verify_report.py"
        man["status"] = "verified" if result["passed"] else "verification_failed"
        man["verification_problems"] = problems
        man_path.write_text(json.dumps(man, ensure_ascii=False, indent=2),
                            encoding="utf-8")
        print("매니페스트 갱신:", man_path, "→ status =", man["status"])
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
