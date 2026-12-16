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


def ask(prompt: str, system: str | None = None, **kw) -> str:
    """한 번 호출하고 본문 텍스트만 돌려준다."""
    msgs = ([{"role": "system", "content": system}] if system else []) + [
        {"role": "user", "content": prompt}
    ]
    r = get_client().chat.completions.create(
        model=model_name(), messages=msgs, **kw
    )
    return r.choices[0].message.content
