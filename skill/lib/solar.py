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


# Upstage 문서가 쓰는 값. minimal·low 는 추론을 끄고 medium·high 가 켠다.
# "max" 는 Upstage 문서에 없다. 게이트웨이가 받아 주는지는 check_reasoning.py 로 확인한다.
REASONING_LEVELS = ("minimal", "low", "medium", "high")


def reasoning_effort() -> str | None:
    """.env 의 SOLAR_REASONING_EFFORT. 비어 있으면 모델 기본값으로 둔다.

    값을 여기서 막지 않는다. 게이트웨이가 무엇을 받아 주는지는 문서가 아니라
    실제 호출로만 알 수 있어서, 모르는 값도 일단 보내 보고 거부되면 빼고 다시 건다
    (generate_report._ask 가 그 되돌리기를 한다).
    """
    load_env()
    value = os.environ.get("SOLAR_REASONING_EFFORT", "").strip()
    return value or None


def max_output_tokens(default: int = 16000) -> int:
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
