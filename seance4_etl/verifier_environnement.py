"""Vérifie que le poste est prêt pour le TD : python verifier_environnement.py"""
import sys
from pathlib import Path

ok = True


def check(condition: bool, message: str, conseil: str = "") -> None:
    global ok
    print(("[OK]  " if condition else "[KO]  ") + message + ("" if condition or not conseil else f"\n      -> {conseil}"))
    ok = ok and condition


check(sys.version_info >= (3, 10), f"Python {sys.version.split()[0]} (3.10 minimum)",
      "installez Python 3.10 ou plus récent, ou ouvrez le dépôt dans GitHub Codespaces")
try:
    import pandas as pd
    version = tuple(int(x) for x in pd.__version__.split(".")[:2])
    check(version >= (2, 0), f"pandas {pd.__version__} (2.0 minimum)", "pip install -r requirements.txt")
except ImportError:
    check(False, "pandas absent", "pip install -r requirements.txt")

racine = Path(__file__).resolve().parent
dates = sorted(p.name for p in (racine / "data").glob("2026-01-*") if p.is_dir())
check(len(dates) == 8, f"{len(dates)} dossiers d'extraction dans data/ (8 attendus)", "clonez à nouveau le dépôt")
check((racine / "partie1-2_etl" / "data_test").is_dir(), "jeu de test partie1-2_etl/data_test présent")

print("\nTout est prêt : cd partie1-2_etl puis python test_etl.py" if ok else "\nCorrigez les points [KO] avant de commencer.")
sys.exit(0 if ok else 1)
