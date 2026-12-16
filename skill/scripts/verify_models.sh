#!/usr/bin/env bash
# 5개 도구이 실제로 예측을 내는지 확인한다. import만 보지 않는다.
# 사용: bash scripts/verify_models.sh   (Git Bash)
cd "$(dirname "$0")/.." || exit 1
PASS=0; FAIL=0
ok(){ echo "[OK]   $1"; PASS=$((PASS+1)); }
ng(){ echo "[FAIL] $1 :: $2"; FAIL=$((FAIL+1)); }
W=/c/Users/AMOS/miniforge3/envs
WSL(){ MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu -- bash -lc "source ~/miniforge3/etc/profile.d/conda.sh && conda activate $1 && $2"; }

echo "--- 1/5 AiZynthFinder"
r=$("$W/aizynth/python.exe" -I -c "
from aizynthfinder.aizynthfinder import AiZynthFinder
f=AiZynthFinder(configfile=r'D:\ai_organic_synthesis\final-project\models\aizynthfinder\config.yml')
f.stock.select('zinc'); f.expansion_policy.select('uspto'); f.filter_policy.select('uspto')
f.target_smiles='CC(=O)Oc1ccccc1C(=O)O'; f.config.search.iteration_limit=20
f.tree_search(); f.build_routes(); print(len(f.routes))" 2>/dev/null | tail -1)
[ "${r:-0}" -gt 0 ] 2>/dev/null && ok "AiZynthFinder: $r routes" || ng "AiZynthFinder" "no routes"

echo "--- 2/5 ASKCOS"
docker start context_recommender >/dev/null 2>&1; sleep 20
curl -s --max-time 120 http://127.0.0.1:9901/api/v1/condition_cleaned -H "Content-Type: application/json" \
  -d '{"smiles":"CC(=O)O.Fc1ccccc1Nc1cccc2ccccc12>>Cc1c2cccc(F)c2nc2c1ccc1ccccc12","reagents":["CC(=O)O"],"n_conditions":2}' \
  2>/dev/null | grep -q '\[\[' && ok "ASKCOS: conditions returned" || ng "ASKCOS" "no response"

echo "--- 3/5 DRFP"
"$W/synthesis-main/python.exe" -c "from drfp import DrfpEncoder; print(int(DrfpEncoder.encode(['CC(=O)O.OCC>>CC(=O)OCC.O'])[0].sum()))" 2>/dev/null \
  | grep -qE '^[0-9]+$' && ok "DRFP: fingerprint" || ng "DRFP" "encode failed"

echo "--- 4/5 rxn_yields"
WSL yields "cd /mnt/d/ai_organic_synthesis/final-project && python work/smoke_yields.py" 2>/dev/null \
  | grep -q 'YIELDS ok' && ok "rxn_yields: predictions" || ng "rxn_yields" "predict failed"

echo "--- 5/5 Parrot"
rm -f external/Parrot/test_files/pred_verify.csv
WSL parrot "cd /mnt/d/ai_organic_synthesis/final-project/external/Parrot && python inference.py --gpu -1 --config_path configs/config_inference_use_uspto.yaml --input_path test_files/input_smoke.txt --output_path test_files/pred_verify.csv --num_workers 2" >/dev/null 2>&1
if [ -s external/Parrot/test_files/pred_verify.csv ]; then
  n=$(($(wc -l < external/Parrot/test_files/pred_verify.csv) - 1))
  ok "Parrot: $n condition rows"
else
  ng "Parrot" "inference produced no output"
fi

echo; echo "PASS=$PASS FAIL=$FAIL"
[ "$FAIL" -eq 0 ]
