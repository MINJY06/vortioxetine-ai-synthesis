"""AiZynthFinder 가 제안한 경로를 정방향으로 되돌려 검사한다.

역합성 모델은 '목표물을 무엇으로 쪼갤까'만 답한다. 그 역이 실제로 성립하는지,
그리고 그 조건에서 **다른 생성물이 같이 나오지는 않는지**는 답하지 않는다.
이 스크립트는 AiZynthFinder 가 실제로 사용한 반응 템플릿을 꺼내 좌우를 뒤집고,
RDKit 으로 반응물에 적용해 나올 수 있는 생성물을 전부 열거한다.

무엇을 알 수 있고 무엇은 알 수 없는가
  알 수 있다 — 템플릿이 제안한 자리 말고 다른 자리에서도 반응이 성립하는지
               (자리 선택성), 그리고 같은 템플릿이 생성물에 한 번 더 작동하는지
               (과다 치환).
  알 수 없다 — 이 반응이 실제로 일어나는지, 수율이 얼마인지. 템플릿은 USPTO
               반응에서 뽑은 규칙이므로 같은 출처의 규칙으로 자기 자신을 검사하는
               셈이고, 실험의 대체물이 아니다.

사용:
  python skill/scripts/validate_route_forward.py \
      --routes results/screen_<실행ID>/vortioxetine_routes.json \
      --rank 6 --output results/route_check_<실행ID>/forward_check.json
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem

RDLogger.DisableLog("rdApp.*")

ROOT = Path(__file__).resolve().parents[2]


def collect_reactions(node, acc):
    """AiZynth 경로 트리에서 reaction 노드를 위에서부터 차례로 모은다."""
    if isinstance(node, dict):
        if node.get("type") == "reaction":
            acc.append(node)
        for child in node.get("children") or []:
            collect_reactions(child, acc)
    return acc


def reverse_template(template):
    """역합성 템플릿(생성물>>반응물)의 좌우를 바꿔 정방향으로 만든다."""
    left, _, right = template.partition(">>")
    return right + ">>" + left


def run_forward(smarts, reactant_smiles):
    """정방향 템플릿을 반응물에 적용해 나온 생성물을 중복 없이 센다."""
    rxn = AllChem.ReactionFromSmarts(smarts)
    mols = tuple(Chem.MolFromSmiles(s) for s in reactant_smiles)
    if any(m is None for m in mols):
        raise ValueError("SMILES 를 읽지 못했다: %s" % reactant_smiles)
    counts = {}
    for tup in rxn.RunReactants(mols):
        for m in tup:
            try:
                Chem.SanitizeMol(m)
            except Exception:
                continue
            smi = Chem.MolToSmiles(m)
            counts[smi] = counts.get(smi, 0) + 1
    return counts


def split_mapped(mapped):
    """매핑된 반응 SMILES 에서 원자 번호를 떼고 반응물·생성물을 꺼낸다."""
    prod, _, reacts = mapped.partition(">>")   # AiZynth 는 역방향으로 적는다
    def clean(block):
        out = []
        for part in block.split("."):
            m = Chem.MolFromSmiles(part)
            if m is None:
                continue
            for a in m.GetAtoms():
                a.SetAtomMapNum(0)
            out.append(Chem.MolToSmiles(m))
        return out
    return clean(reacts), clean(prod)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--routes", required=True, type=Path, help="AiZynth 경로 JSON")
    ap.add_argument("--rank", type=int, required=True, help="검사할 경로 순위")
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()

    if args.output.exists():
        raise FileExistsError("기존 결과를 덮어쓰지 않음: %s" % args.output)

    routes = json.loads(args.routes.read_text(encoding="utf-8"))
    picked = [r for r in routes if r.get("rank") == args.rank]
    if not picked:
        raise SystemExit("rank %d 경로가 없다. 있는 순위: %s"
                         % (args.rank, [r.get("rank") for r in routes][:10]))
    route = picked[0]

    rxs = collect_reactions(route.get("tree", route), [])
    # 트리는 목표물에서 출발물질 쪽으로 내려가므로, 정방향 순서로 뒤집는다.
    rxs = list(reversed(rxs))

    steps, problems = [], []
    for i, node in enumerate(rxs, 1):
        md = node.get("metadata", {})
        template = md.get("template", "")
        reactants, products = split_mapped(md.get("mapped_reaction_smiles", ""))
        expected = products[0] if products else None
        fwd = reverse_template(template)
        counts = run_forward(fwd, reactants)
        made = sorted(counts)
        ok = expected is not None and made == [Chem.CanonSmiles(expected)]

        # 같은 템플릿이 자기 생성물에 한 번 더 작동하는가 (과다 치환 위험)
        again = {}
        if expected:
            try:
                again = run_forward(fwd, [reactants[0], Chem.CanonSmiles(expected)])
            except Exception:
                again = {}
            again.pop(Chem.CanonSmiles(expected), None)

        step = {
            "step": i,
            "policy_probability": md.get("policy_probability"),
            "retro_template": template,
            "forward_template": fwd,
            "reactants": reactants,
            "expected_product": Chem.CanonSmiles(expected) if expected else None,
            "products_from_template": [{"smiles": s, "times_applied": counts[s]} for s in made],
            "single_product": ok,
            "repeat_application_products": sorted(again),
            "can_react_again": bool(again),
        }
        steps.append(step)

        if not ok:
            problems.append("%d단계: 템플릿이 만든 생성물이 경로의 주장과 다르다 (%d종)"
                            % (i, len(made)))
        if again:
            problems.append("%d단계: 같은 템플릿이 생성물에 한 번 더 작동한다. "
                            "한 번만 붙는 것은 경로가 아니라 조건이 정해야 한다." % i)

    result = {
        "checked_utc": datetime.now(timezone.utc).isoformat(),
        "routes_file": str(args.routes).replace("\\", "/"),
        "rank": args.rank,
        "n_steps": len(steps),
        "method": ("AiZynthFinder 가 사용한 역합성 템플릿의 좌우를 바꿔 RDKit 으로 "
                   "반응물에 적용하고, 나올 수 있는 생성물을 전부 열거했다."),
        "scope": ("템플릿 수준의 자리 선택성과 과다 치환만 본다. 반응이 실제로 일어나는지, "
                  "수율이 얼마인지는 알 수 없다. 템플릿과 AiZynthFinder 정책이 같은 USPTO "
                  "출처이므로 독립적인 검증이 아니다."),
        "steps": steps,
        "findings": problems or ["모든 단계에서 템플릿이 경로의 주장과 같은 생성물 하나만 만들었다."],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print("rank %d 경로, 반응 %d단계 정방향 검사" % (args.rank, len(steps)))
    for s in steps:
        mark = "일치" if s["single_product"] else "불일치"
        print("  %d단계: 생성물 %d종 -> %s" % (s["step"], len(s["products_from_template"]), mark))
        if s["can_react_again"]:
            print("          주의: 같은 템플릿이 한 번 더 작동 -> %s"
                  % s["repeat_application_products"][0])
    print("저장: %s" % args.output)


if __name__ == "__main__":
    main()
