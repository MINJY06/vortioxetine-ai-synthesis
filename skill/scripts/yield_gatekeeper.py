"""
수율 예측 자동 차단기 - 사람이 반응을 하나하나 보지 않아도 되게 한다.

왜 완벽한 필터가 가능한가
-------------------------
Buchwald-Hartwig 모델의 학습 데이터는 전수조합 설계다:
    아릴할라이드 15 x 리간드 4 x 염기 3 x 첨가제 22 = 3,960 조합 (실데이터 3,955건)
    아민은 소스코드에 4-메틸아닐린으로 고정.
즉 적용범위가 '통계로 추정할 분포'가 아니라 '대조하면 되는 유한 명단'이다.
따라서 1차 검사(명부 대조)는 근사가 아니라 정확하다.

3단 검사
--------
  1. 명부 대조   : 반응물 성분이 전부 학습 명단에 있는가 (열거 가능할 때 - 정확)
  2. 구조 조건   : 모델의 입력 템플릿이 요구하는 구조를 만족하는가 (형식 위반 탐지)
  3. 지문 거리   : 학습 반응과의 최대 Tanimoto (명단이 없는 모델용 대비책 - 통계적)
하나라도 걸리면 차단하고, 어떤 검사에서 왜 걸렸는지 적어 돌려준다.
"""
import argparse, json
from pathlib import Path

import pandas as pd
from rdkit import Chem
from rdkit.Chem import rdChemReactions
from rdkit import RDLogger

RDLogger.DisableLog("rdApp.*")

ROOT = Path(__file__).resolve().parents[2]
SKILL = Path(__file__).resolve().parents[1]   # 스킬 폴더(자기 자신)
XLSX = ROOT / "external/drfp/data/Dreher_and_Doyle_input_data.xlsx"

FIXED_AMINE = "Cc1ccc(N)cc1"          # 소스코드 하드코딩
PD_CATALYST = "O=S(=O)(O[Pd]1~[NH2]C2C=CC=CC=2C2C=CC=CC1=2)C(F)(F)F"
FWD_TPL = ('[F,Cl,Br,I]-[c;H0;D3;+0:1](:[c,n:2]):[c,n:3].[NH2;D1;+0:4]-[c:5]'
           '>>[c,n:2]:[c;H0;D3;+0:1](:[c,n:3])-[NH;D2;+0:4]-[c:5]')
ARYL_HALIDE_SMARTS = "[F,Cl,Br,I]-[c;H0;D3;+0](:[c,n]):[c,n]"
PRIMARY_ARYL_AMINE_SMARTS = "[NH2;D1;+0]-[c]"
DEFAULT_TANIMOTO_THRESHOLD = 0.848     # 적용범위 안 1188건의 최솟값 (detector_validation.json)


def canon(s):
    m = Chem.MolFromSmiles(str(s))
    return Chem.MolToSmiles(m) if m else None


class YieldGatekeeper:
    ROSTER_FILE = SKILL / "configs/gatekeeper_roster.json"

    @classmethod
    def build_roster(cls, sheet="FullCV_01", n_train=2767):
        """학습 반응을 한 번만 생성해 명단 파일로 고정한다.

        매 실행마다 다시 만들면 안 되는 이유: RDKit 버전에 따라 Pd 착물의 배위결합 표기를
        파싱하지 못해(2021.03.5 실패 / 2026.03.6 성공) 학습 반응 생성 자체가 깨지고,
        그 결과 정상 반응까지 전부 차단된다. 최신 RDKit에서 한 번 만들어 파일로 박아둔다.
        """
        import sys
        sys.path.insert(0, str(ROOT / "external/rxn_yields"))
        from rxn_yields.data import generate_buchwald_hartwig_rxns
        df = pd.read_excel(XLSX, sheet_name=sheet)
        rxns = generate_buchwald_hartwig_rxns(df)
        if any(r is None for r in rxns):
            raise RuntimeError("학습 반응 생성 실패. 최신 RDKit 환경에서 실행하십시오.")
        train = list(rxns[:n_train])
        raw, cano = set(), set()
        for r in train:
            for comp in r.split(">>")[0].split("."):
                raw.add(comp)
                c = canon(comp)
                if c:
                    cano.add(c)
        df_tr = df.iloc[:n_train]
        roster = {col: sorted({canon(x) for x in df_tr[col].dropna().unique()})
                  for col in ["Aryl halide", "Ligand", "Base", "Additive"]}
        roster["Amine"] = [canon(FIXED_AMINE)]
        payload = {"sheet": sheet, "n_train": n_train,
                   "rdkit_version": __import__("rdkit").__version__,
                   "known_raw": sorted(raw), "known_canonical": sorted(cano),
                   "roster": roster}
        cls.ROSTER_FILE.parent.mkdir(parents=True, exist_ok=True)
        cls.ROSTER_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return payload

    def __init__(self, sheet="FullCV_01", n_train=2767, tanimoto_threshold=DEFAULT_TANIMOTO_THRESHOLD):
        if not self.ROSTER_FILE.is_file():
            raise FileNotFoundError(
                f"명단 파일이 없습니다: {self.ROSTER_FILE}\n"
                f"최신 RDKit 환경에서 'python skill/scripts/yield_gatekeeper.py --build-roster' 를 먼저 실행하십시오.")
        payload = json.loads(self.ROSTER_FILE.read_text(encoding="utf-8"))
        self._train_rxns = None
        # 원문 대조가 1순위, 정규화 대조가 2순위. 구버전 RDKit이 Pd 착물을 파싱하지 못해도
        # 원문이 일치하면 통과시키므로 환경이 달라도 같은 판정이 나온다.
        self.known_raw = set(payload["known_raw"])
        self.known = set(payload["known_canonical"])
        self.roster = {k: set(v) for k, v in payload["roster"].items()}
        self.roster["Catalyst"] = self.known_raw - set().union(*self.roster.values())
        self.roster_meta = {"built_with_rdkit": payload.get("rdkit_version"), "sheet": payload["sheet"]}
        self.tanimoto_threshold = tanimoto_threshold
        self.rxn_tpl = rdChemReactions.ReactionFromSmarts(FWD_TPL)
        self._train_fps = None
        self._train_rxns = None

    # ---------- 검사 1: 명부 대조 ----------
    def check_roster(self, reactants):
        unknown = []
        for r in reactants:
            if r in self.known_raw:          # 원문이 학습 반응에 그대로 등장
                continue
            c = canon(r)
            if c is not None and c in self.known:
                continue
            unknown.append({"smiles": c or r,
                            "issue": "학습 명단에 없음" if c else "학습 명단에 없고 파싱도 실패"})
        return {"ok": not unknown, "unknown_components": unknown,
                "roster_sizes": {k: len(v) for k, v in self.roster.items()},
                "n_known_components": len(self.known_raw)}

    # ---------- 검사 2: 구조 조건 ----------
    def check_structure(self, reactants):
        mols = [Chem.MolFromSmiles(r) for r in reactants]
        mols = [m for m in mols if m is not None]
        aryl = Chem.MolFromSmarts(ARYL_HALIDE_SMARTS)
        amine = Chem.MolFromSmarts(PRIMARY_ARYL_AMINE_SMARTS)
        has_aryl = [m for m in mols if m.HasSubstructMatch(aryl)]
        has_amine = [m for m in mols if m.HasSubstructMatch(amine)]
        fires = False
        if has_aryl and has_amine:
            fires = len(self.rxn_tpl.RunReactants((has_aryl[0], has_amine[0]))) > 0
        problems = []
        if not has_aryl:
            problems.append("아릴 할라이드(방향족 탄소에 붙은 F/Cl/Br/I)를 찾을 수 없음")
        if not has_amine:
            problems.append("1차 방향족 아민([NH2]-c)을 찾을 수 없음 - 모델은 이 형태만 받음")
        if has_aryl and has_amine and not fires:
            problems.append("정방향 템플릿이 발화하지 않음")
        return {"ok": not problems, "problems": problems, "template_fires": fires}

    # ---------- 검사 3: 지문 거리 ----------
    def _ensure_train_fps(self):
        if self._train_fps is not None:
            return
        import numpy as np
        from drfp import DrfpEncoder
        self._train_fps = np.asarray(
            DrfpEncoder.encode(np.array(self._train_rxns), n_folded_length=2048, radius=3, rings=True),
            dtype=bool)

    def check_distance(self, rxn_smiles):
        import numpy as np
        from drfp import DrfpEncoder
        self._ensure_train_fps()
        q = np.asarray(DrfpEncoder.encode(np.array([rxn_smiles]), n_folded_length=2048,
                                          radius=3, rings=True), dtype=bool)[0]
        T = self._train_fps
        inter = (T & q).sum(1).astype(float)
        union = q.sum() + T.sum(1) - inter
        sim = float(np.divide(inter, union, out=np.zeros_like(union, dtype=float), where=union > 0).max())
        return {"ok": sim >= self.tanimoto_threshold, "max_tanimoto": sim,
                "threshold": self.tanimoto_threshold}

    # ---------- 종합 ----------
    def check(self, rxn_smiles, with_distance=False):
        if ">>" not in rxn_smiles:
            return {"verdict": "BLOCK", "reasons": ["반응 SMILES 형식이 아님 ('>>' 없음)"]}
        reactants = [x for x in rxn_smiles.split(">>")[0].split(".") if x]
        checks = {"roster": self.check_roster(reactants), "structure": self.check_structure(reactants)}
        if with_distance:
            checks["distance"] = self.check_distance(rxn_smiles)
        reasons = []
        if not checks["roster"]["ok"]:
            for u in checks["roster"]["unknown_components"][:5]:
                reasons.append(f"[명부] {u['smiles'][:60]} - {u['issue']}")
        if not checks["structure"]["ok"]:
            reasons += [f"[구조] {p}" for p in checks["structure"]["problems"]]
        if with_distance and not checks["distance"]["ok"]:
            reasons.append(f"[거리] 최대 유사도 {checks['distance']['max_tanimoto']:.3f} "
                           f"< 임계값 {checks['distance']['threshold']:.3f}")
        return {"verdict": "BLOCK" if reasons else "PASS", "reasons": reasons, "checks": checks}


def main():
    import sys
    try:   # Windows cp949 콘솔에서도 한글/기호가 깨지지 않도록
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="수율 예측 전 적용범위 자동 검사")
    ap.add_argument("--input", help="반응 SMILES 한 줄에 하나")
    ap.add_argument("--output")
    ap.add_argument("--with-distance", action="store_true")
    ap.add_argument("--build-roster", action="store_true",
                    help="명단 파일을 다시 만든다(최신 RDKit 환경에서 1회만)")
    args = ap.parse_args()

    if args.build_roster:
        pl = YieldGatekeeper.build_roster()
        print(f"명단 저장: {YieldGatekeeper.ROSTER_FILE}")
        print(f"  RDKit {pl['rdkit_version']} / 성분 {len(pl['known_raw'])}개")
        return

    if not args.input:
        ap.error("--input 또는 --build-roster 가 필요합니다")
    gk = YieldGatekeeper()
    rxns = [l.strip() for l in Path(args.input).read_text(encoding="utf-8").splitlines() if l.strip()]
    out = [dict(reaction_smiles=r, **gk.check(r, args.with_distance)) for r in rxns]
    n_block = sum(1 for o in out if o["verdict"] == "BLOCK")
    print(f"검사 {len(out)}건 -> 통과 {len(out)-n_block}  차단 {n_block}")
    for o in out[:5]:
        print(f"  {o['verdict']:5s} {o['reaction_smiles'][:60]}...")
        for r in o["reasons"][:2]:
            print(f"        {r}")
    if args.output:
        Path(args.output).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print("저장:", args.output)


if __name__ == "__main__":
    main()
