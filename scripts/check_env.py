"""환경 점검: 각 도구가 import/실행 가능한지 확인한다.

사용 (Windows):
  C:\\Users\\AMOS\\miniforge3\\envs\\synthesis-main\\python.exe scripts\\check_env.py
"""
import importlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ok = True


def row(name, passed, detail=""):
    global ok
    ok &= bool(passed)
    print(f"[{'OK' if passed else 'FAIL'}] {name:<28} {detail}")


for mod in ("rdkit", "drfp", "docx", "openai", "pandas", "matplotlib"):
    try:
        m = importlib.import_module(mod)
        row(f"import {mod}", True, getattr(m, "__version__", ""))
    except Exception as e:  # noqa: BLE001
        row(f"import {mod}", False, str(e)[:80])

for name in ("external/aizynthfinder", "external/context_recommender",
             "external/Parrot", "external/rxn_yields", "external/drfp"):
    row(f"repo {name}", (ROOT / name / ".git").exists())

cfg = ROOT / "models" / "aizynthfinder" / "config.yml"
row("aizynthfinder config.yml", cfg.exists(), str(cfg))

mopac = shutil.which("mopac") or r"C:\Users\AMOS\miniforge3\envs\mopac-env\Library\bin\mopac.exe"
row("mopac", Path(mopac).exists(), mopac)

sys.exit(0 if ok else 1)
