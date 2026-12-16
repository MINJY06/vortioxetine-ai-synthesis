"""Solar Pro 4 연결 확인. API 키 값은 절대 출력하지 않는다.

사용 (Windows):
  C:/Users/AMOS/miniforge3/envs/synthesis-main/python.exe scripts/check_solar.py
"""
import sys
from pathlib import Path

# Windows 콘솔 기본 코드페이지(cp949)에서 한글이 깨지는 것을 막는다.
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skill" / "lib"))
import solar  # noqa: E402

env = solar.load_env()
key = env.get("UPSTAGE_API_KEY", "")
print(f"base_url : {env.get('UPSTAGE_BASE_URL')}")
print(f"model    : {env.get('SOLAR_MODEL')}")
print(f"api_key  : {'설정됨 (길이 %d)' % len(key) if key else '비어 있음'}")

if not key:
    print("\n>> .env의 UPSTAGE_API_KEY가 비어 있습니다. 키를 넣고 다시 실행하세요.")
    sys.exit(1)

try:
    out = solar.ask("한국어로 '연결 확인 완료'라고만 답하세요.", max_tokens=30)
    print(f"\n[OK] 응답: {out.strip()}")
except Exception as e:
    msg = str(e)
    if key and key in msg:
        msg = msg.replace(key, "<REDACTED>")
    print(f"\n[FAIL] {type(e).__name__}: {msg[:300]}")
    sys.exit(1)
