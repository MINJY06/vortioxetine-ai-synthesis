"""ASKCOS v2 context_recommender 로 반응 조건 예측.

Parrot과의 차이: ASKCOS는 온도를 함께 예측한다(Parrot은 온도 출력이 없음).
서버: docker run ... -p 9901:9901 context_recommender:1.0-cpu
"""
import argparse, json, urllib.request
from pathlib import Path

BASE = "http://localhost:9901"


def post(path, payload, timeout=180):
    req = urllib.request.Request(BASE + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--endpoint", default="/api/v1/condition")
    ap.add_argument("--n", type=int, default=10)
    args = ap.parse_args()

    out = Path(args.output)
    if out.exists():
        raise FileExistsError(f"기존 결과를 덮어쓰지 않음: {out}")

    rxns = [l.strip() for l in Path(args.input).read_text(encoding="utf-8").splitlines() if l.strip()]
    results = []
    for r in rxns:
        try:
            body = post(args.endpoint, {"smiles": r, "n_conditions": args.n})
            results.append({"reaction_smiles": r, "ok": True, "recommendations": body})
        except Exception as e:
            results.append({"reaction_smiles": r, "ok": False,
                            "error": f"{type(e).__name__}: {str(e)[:300]}"})
    out.write_text(json.dumps({"endpoint": args.endpoint, "n_conditions": args.n,
                               "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = sum(1 for x in results if x["ok"])
    print(f"ASKCOS: {ok}/{len(results)} 성공 -> {out}")


if __name__ == "__main__":
    main()
