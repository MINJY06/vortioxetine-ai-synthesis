# -*- coding: utf-8 -*-
"""게이트웨이가 어떤 reasoning_effort 를 받아 주는지 실제로 던져 본다.

왜 필요한가
-----------
Upstage 문서가 적어 둔 값(minimal / low / medium / high)과 학교 AIMy 게이트웨이가
실제로 받아 주는 값이 같다는 보장이 없다. 게이트웨이는 모르는 값을 그냥 무시하기도 하고
400 으로 튕기기도 한다. 둘은 겉으로 구별되지 않는다 - 둘 다 "답은 왔다" 이기 때문이다.

그래서 받아 주는지(400 이 아닌지)와 실제로 추론을 했는지(reasoning_tokens 가 0 이 아닌지)를
따로 본다. 400 이 아닌데 추론 토큰이 0 이면 그 값은 조용히 무시된 것이다.

쓰는 법
-------
    python skill/scripts/check_reasoning.py
    python skill/scripts/check_reasoning.py --levels medium high --prompt-chars 40000

결과를 보고 .env 의 SOLAR_REASONING_EFFORT 를 정한다.
"""
import argparse
import sys
import time
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "lib"))
import solar  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

QUESTION = (
    "다음을 풀고 답만 한국어 한 문장으로 쓴다. 어떤 반응의 수율이 48.1 % 인데 모델이 "
    "64.7 % 로 예측했다. 예측이 실제보다 몇 %p 높은가, 그리고 그 오차가 실제값의 몇 % 인가."
)


def probe(client, level, filler):
    """한 단계를 실제로 호출해 본다. 돌려주는 것은 (상태, 추론토큰, 초, 메모)."""
    kw = dict(model=solar.model_name(), max_tokens=400, temperature=0.2,
              messages=[{"role": "user", "content": filler + QUESTION}])
    if level is not None:
        kw["reasoning_effort"] = level
    t0 = time.time()
    try:
        r = client.with_options(timeout=180, max_retries=0).chat.completions.create(**kw)
    except Exception as exc:
        return "거부", None, time.time() - t0, "%s: %s" % (type(exc).__name__, str(exc)[:90])
    secs = time.time() - t0
    usage = getattr(r, "usage", None)
    detail = getattr(usage, "completion_tokens_details", None) if usage else None
    rt = getattr(detail, "reasoning_tokens", None) if detail else None
    if level is None:
        return "기본값", rt, secs, "보내지 않았을 때의 기준"
    if rt is None:
        return "받음", None, secs, "추론 토큰을 보고하지 않는다 - 켜졌는지 알 수 없다"
    if rt == 0:
        return "무시됨", 0, secs, "400 은 아니지만 추론을 하지 않았다"
    return "켜짐", rt, secs, ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--levels", nargs="*",
                    default=list(solar.REASONING_LEVELS) + ["max"],
                    help="시험할 값. 기본은 문서의 네 단계 + max")
    ap.add_argument("--prompt-chars", type=int, default=0,
                    help="앞에 채움 글을 붙여 긴 프롬프트를 흉내 낸다. 보고서는 약 86,000 자다")
    args = ap.parse_args()

    filler = ""
    if args.prompt_chars > 0:
        filler = ("이 줄은 프롬프트 길이를 맞추려고 넣은 채움 글이며 문제와 상관이 없다. "
                  * (args.prompt_chars // 45 + 1))[:args.prompt_chars] + "\n\n"

    client = solar.get_client()
    print("모델 %s / 프롬프트 %s 자\n" % (solar.model_name(), format(len(filler) + len(QUESTION), ",")))
    print("%-10s %-8s %12s %8s   %s" % ("단계", "상태", "추론 토큰", "초", "메모"))
    print("-" * 76)
    rows = []
    for level in [None] + list(args.levels):
        state, rt, secs, note = probe(client, level, filler)
        rows.append((level, state, rt))
        print("%-10s %-8s %12s %8.1f   %s"
              % (level or "(안 보냄)", state, "-" if rt is None else format(rt, ","), secs, note))

    baseline = rows[0][1]
    usable = [lv for lv, st, rt in rows if lv and st == "켜짐"]
    print()
    # 기준선까지 거부되면 reasoning 과 상관없는 문제다. 여기서 끊어 말해 주지 않으면
    # "추론이 안 켜진다" 로 잘못 읽게 된다. 402 는 크레딧, 401 은 키, 404 는 모델 이름이다.
    if baseline == "거부":
        print("reasoning_effort 를 보내지 않은 호출까지 거부되었다. 추론 설정과 무관한 문제다.")
        print("  402  크레딧 소진 또는 미발급 - 덕성포털 AIMy 에서 잔액을 확인한다")
        print("  401  키가 틀렸다 - .env 의 UPSTAGE_API_KEY")
        print("  404  모델 이름이나 base_url 이 틀렸다 - .env 의 SOLAR_MODEL / UPSTAGE_BASE_URL")
        print("먼저 python skill/scripts/check_solar.py 로 연결부터 확인한 뒤 다시 돌린다.")
    elif usable:
        print("추론이 실제로 켜지는 값: %s" % ", ".join(usable))
        print(".env 에 SOLAR_REASONING_EFFORT=<값> 을 적는다.")
        print("높은 단계를 쓸 때는 SOLAR_MAX_OUTPUT_TOKENS 도 함께 올린다. "
              "추론 토큰이 출력 쪽에서 깎이기 때문이다.")
    else:
        print("추론이 켜진 값이 없다. 이 게이트웨이에서는 reasoning_effort 로 깊이를 "
              "조절할 수 없다는 뜻이므로, .env 의 SOLAR_REASONING_EFFORT 는 비워 둔다.")


if __name__ == "__main__":
    main()
