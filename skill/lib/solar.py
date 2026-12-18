"""Solar Pro 4 (Upstage) 호출 래퍼.

Upstage는 OpenAI 호환 API다. .env에서 설정을 읽고, 키는 로그에 남기지 않는다.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_env(path: Path | None = None) -> dict[str, str]:
    """의존성 없이 .env를 읽는다 (python-dotenv 없어도 동작)."""
    path = path or ROOT / ".env"
    out: dict[str, str] = {}
    if path.exists():
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            out[k.strip()] = v.strip().strip('"').strip("'")
    for k, v in out.items():
        os.environ.setdefault(k, v)
    return out


def get_client():
    """OpenAI 클라이언트를 Upstage 엔드포인트로 만들어 돌려준다."""
    load_env()
    key = os.environ.get("UPSTAGE_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "UPSTAGE_API_KEY가 비어 있습니다. "
            f"{ROOT / '.env'} 파일에 키를 입력하세요."
        )
    from openai import OpenAI

    return OpenAI(
        api_key=key,
        base_url=os.environ.get("UPSTAGE_BASE_URL", "https://api.upstage.ai/v1"),
    )


def model_name() -> str:
    load_env()
    return os.environ.get("SOLAR_MODEL", "solar-pro4")


# 2026-12-18 에 opencode 모델 카탈로그(upstage/solar-pro4)에서 다시 확인한 값이다.
# 예전에 "max 는 Upstage 문서에 없다" 고 적어 두었는데 그 사이 늘었다. xhigh 와 max 가 있다.
# 게이트웨이가 실제로 받아 주는지는 여전히 check_reasoning.py 로 확인한다.
REASONING_LEVELS = ("none", "minimal", "low", "medium", "high", "xhigh", "max")


def reasoning_effort() -> str | None:
    """.env 의 SOLAR_REASONING_EFFORT. 비어 있으면 모델 기본값으로 둔다.

    값을 여기서 막지 않는다. 게이트웨이가 무엇을 받아 주는지는 문서가 아니라
    실제 호출로만 알 수 있어서, 모르는 값도 일단 보내 보고 거부되면 빼고 다시 건다
    (generate_report._ask 가 그 되돌리기를 한다).
    """
    load_env()
    value = os.environ.get("SOLAR_REASONING_EFFORT", "").strip()
    return value or None


def context_tokens(default: int = 500_000) -> int:
    """.env 의 SOLAR_CONTEXT_TOKENS. 이 모델이 한 번에 받는 입력+출력 토큰 수.

    이 값은 API 에 보내는 파라미터가 아니다. OpenAI 호환 chat completions 에는 컨텍스트를
    키우는 인자가 없다. 컨텍스트는 모델이 정하는 값이고, 여기 적는 것은 '우리가 아는 그 모델의
    한도' 다. generate_report 가 프롬프트를 보내기 전에 이 값과 재 보고, 넘치면 호출하지 않고
    멈춘다. 적어 두지 않으면 한도를 넘겼을 때 게이트웨이가 400 을 던지거나 앞을 잘라낸 채
    답을 주는데, 뒤쪽이 잘린 답은 겉으로 멀쩡해 보여서 알아채기 어렵다.

    기본값 500,000 은 opencode.json 에 적힌 값과 맞춘 것이다. 출처에 따라 512K(524,288) 로도,
    실측 384K 로도 적혀 있어 보수적인 쪽을 쓴다.
    """
    load_env()
    try:
        return int(os.environ.get("SOLAR_CONTEXT_TOKENS", "").strip() or default)
    except ValueError:
        return default


def estimate_tokens(text: str) -> int:
    """토큰 수를 넉넉하게 어림한다.

    Solar 의 토크나이저가 없으므로 글자 수를 그대로 토큰 수로 본다. 한글은 글자당 1 토큰에
    가깝고 영문·기호는 그보다 적으므로, 이 어림은 실제보다 크거나 같다. 한도 검사에 쓰는
    값이니 작게 잡는 것보다 크게 잡는 쪽이 안전하다.
    """
    return len(text)


def max_output_tokens(default: int = 32_768) -> int:
    """.env 의 SOLAR_MAX_OUTPUT_TOKENS.

    추론을 켜면 추론 토큰도 출력 쪽에서 깎이므로, 높은 단계를 쓸 때는 올려야 한다.
    """
    load_env()
    try:
        return int(os.environ.get("SOLAR_MAX_OUTPUT_TOKENS", "").strip() or default)
    except ValueError:
        return default


def ask(prompt: str, system: str | None = None, **kw) -> str:
    """한 번 호출하고 본문 텍스트만 돌려준다."""
    msgs = ([{"role": "system", "content": system}] if system else []) + [
        {"role": "user", "content": prompt}
    ]
    r = get_client().chat.completions.create(
        model=model_name(), messages=msgs, **kw
    )
    return r.choices[0].message.content
