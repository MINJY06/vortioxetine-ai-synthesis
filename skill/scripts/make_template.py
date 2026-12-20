# -*- coding: utf-8 -*-
"""보고서 양식을 만든다. Solar 는 이 파일의 빈칸만 채운다.

왜 양식인가
-----------
전에는 Solar 에게 문단 50 개가 담긴 JSON 을 백지에서 만들게 했다. 그러자 지침을 잘못
읽은 Solar 가 그림을 자기 일로 여기고, 넣지 못하자 본문에 "그림 11장은 ... 현재 텍스트
버전에서는 생략되었다" 고 적고 넘어갔다. 그림 0 장짜리 파일이 그렇게 나왔다.

양식 방식에서는 그런 일이 구조적으로 일어나지 않는다. 그림 줄과 표 줄이 **이미 양식에
들어 있고** Solar 는 `【작성: ...】` 블록만 글로 바꾼다. 빠뜨릴 그림이 없다.

표는 Solar 가 내용을 쓰지 않는다. `[표: 이름]` 한 줄만 두고 실제 표는 렌더러가 근거
파일에서 그린다. 모델이 표 숫자를 다시 적으면 근거와 어긋날 수 있기 때문이다.

쓰는 법
-------
    python skill/scripts/make_template.py --evidence <근거.json> --output skill/report_template.md
"""
import argparse
import json
import os
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL.parent
sys.path.insert(0, str(SKILL / "scripts"))
import report_layout as L  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

HEADER = """<!-- 이 파일은 make_template.py 가 만든 양식이다. 손으로 만들지 않는다. -->
<!-- 채우는 사람(모델)에게: 아래 규칙만 지킨다.                              -->
<!--   1. 【작성: ...】 블록을 그 안의 지시대로 글로 바꾼다.                 -->
<!--   2. 그 밖의 줄은 한 글자도 건드리지 않는다. 제목·표 줄·그림 줄 모두.  -->
<!--      그림은 ![설명](경로) 줄로 이미 들어 있다. 지우거나 옮기지 않는다. -->
<!--   3. 표와 그림의 번호를 적지 않는다. 렌더러가 매긴다.                  -->
<!--      가리킬 때는 "아래 표", "그림에 있다" 처럼 쓴다.                   -->
<!--   4. 새 줄을 끼워 넣지 않는다. 문단을 쪼개거나 합치지 않는다.          -->
<!--   5. 【작성】 을 하나라도 남기면 빌드가 거부한다.                      -->
<!--   6. 지시를 본문에 옮기지 않는다. 「…라고 못박는다」, 「…고 가리킨다」 -->
<!--      는 너에게 하는 말이지 보고서 문장이 아니다. 읽는 사람에게 할 말만 -->
<!--      남기고 평서문으로 끝낸다. 남으면 빌드가 거부한다.                 -->
<!--   7. 요약에는 근거에 없는 숫자를 새로 들지 않는다.                     -->
<!--   8. 전자가 어디로 가는지 쓸 때는 반응 전후의 형식전하 합이 같은지     -->
<!--      검산한다. 맞지 않으면 그 문장을 쓰지 않는다.                      -->

# {title}

"""

TITLE = "Vortioxetine: AI-Predicted Synthetic Route, Reaction Conditions, and Yield Applicability"


# 양식을 채우는 모델은 저장소를 **웹으로** 읽는 일이 많다(링크만 받은 Solar Pro 4).
# 그 자리에서 채워 내놓은 마크다운에 상대 경로가 들어 있으면 그림이 한 장도 보이지
# 않는다. 그래서 그림 줄은 raw.githubusercontent 절대 URL 로 적는다. docx 를 만들 때
# 렌더러는 이 경로를 쓰지 않고(그림 줄 개수만 센다) 근거 파일의 figures 칸에서 파일을
# 가져오므로 로컬 렌더링은 그대로다. 상대 경로가 필요하면 --figure-base "" 로 끈다.
FIGURE_BASE = os.environ.get("REPORT_FIGURE_BASE", "https://raw.githubusercontent.com/MINJY06/vortioxetine-ai-synthesis/main")


def _rel(path, out_dir):
    """양식 파일이 놓이는 자리에서 본 그림 경로."""
    if out_dir is None:
        return path.as_posix()
    try:
        return os.path.relpath(path, out_dir).replace("\\", "/")
    except ValueError:          # 다른 드라이브면 상대 경로가 없다
        return path.as_posix()


def _img_src(path, out_dir, base):
    """양식에 적을 그림 주소. base 가 있으면 저장소 뿌리 기준 raw URL 로 적는다."""
    if base:
        try:
            rel = Path(path).resolve().relative_to(ROOT.resolve()).as_posix()
        except ValueError:
            pass                       # 저장소 밖의 그림이면 상대 경로로 떨어진다
        else:
            return base.rstrip("/") + "/" + rel
    return _rel(path, out_dir)


def build(evidence, out_dir=None, figure_base=FIGURE_BASE):
    briefs = L.briefs_from(evidence)
    figs = evidence.get("figures") or {}
    out = [HEADER.format(title=TITLE)]
    for sid in L.SECTIONS:
        out.append("## %s\n" % L.HEADINGS[sid])
        for block in L.LAYOUT[sid]:
            kind = block[0]
            if kind in ("p", "li"):
                slot = block[1]
                tag = "번호 목록 한 항목" if kind == "li" else "문단 하나"
                out.append("<!-- slot: %s/%s -->" % (sid, slot))
                out.append("【작성: [%s] %s】\n" % (tag, briefs[sid][slot]))
            elif kind == "h2":
                out.append("### %s\n" % block[1])
            elif kind == "table":
                out.append("[표: %s]  <!-- 렌더러가 근거 파일에서 그린다. 내용을 쓰지 않는다 -->\n"
                           % block[1])
            elif kind == "fig":
                info = figs.get(block[1]) or {}
                cap = info.get("caption", "")
                try:
                    path = L.figure_path(info)
                except FileNotFoundError as exc:
                    raise FileNotFoundError(
                        "그림 '%s' 를 찾지 못해 양식을 만들지 않는다. %s "
                        "그림 없는 양식은 그림 없는 보고서가 된다." % (block[1], exc)) from exc
                # 죽은 표시가 아니라 진짜 마크다운 이미지 줄로 적는다. 렌더러는 LAYOUT 을 보고
                # 넣지만, 양식을 다른 도구로 변환해도 그림이 따라오게 하려는 것이다.
                # 경로는 **양식 파일에서 본 상대 경로**다. 절대 경로를 적으면 저장소를 옮긴
                # 순간 그림을 못 찾는다. 모델이 그림을 하나도 못 찾은 일이 실제로 있었다.
                out.append("![%s](%s)\n" % (cap, _img_src(path, out_dir, figure_base)))
            elif kind == "note":
                out.append("[기록: %s]\n" % block[1])
    out.append("## %s\n" % L.HEADINGS.get("references", "참고문헌"))
    out.append("[참고문헌]  <!-- 렌더러가 근거 파일에서 만든다 -->\n")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", required=True, type=Path)
    ap.add_argument("--output", type=Path, default=ROOT / "skill" / "report_template.md")
    ap.add_argument("--figure-base", default=FIGURE_BASE,
                    help="그림 줄에 적을 주소의 앞부분. 빈 문자열이면 상대 경로로 적는다")
    args = ap.parse_args()
    ev = json.loads(args.evidence.read_text(encoding="utf-8"))
    text = build(ev, args.output.resolve().parent, args.figure_base)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(text, encoding="utf-8")
    slots = sum(L.expected_paragraphs(s) for s in L.SECTIONS)
    figs = len([b for s in L.SECTIONS for b in L.LAYOUT[s] if b[0] == "fig"])
    tbls = len([b for s in L.SECTIONS for b in L.LAYOUT[s] if b[0] == "table"])
    print("양식: %s" % args.output)
    print("  빈칸 %d 개, 그림 줄 %d, 표 줄 %d" % (slots, figs, tbls))


if __name__ == "__main__":
    main()
