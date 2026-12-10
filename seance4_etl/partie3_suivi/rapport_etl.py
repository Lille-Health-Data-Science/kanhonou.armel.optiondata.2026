"""Rapport d'exécution HTML d'un run de l'ETL.

Usage :
    python rapport_etl.py --date-extraction 2026-01-10
    python rapport_etl.py --id-execution "2026-12-10 15:42:07.123"
"""
import argparse
from pathlib import Path

import pandas as pd


def choisir_execution(chargement: pd.DataFrame, id_execution=None, date_extraction=None) -> pd.Series:
    """La ligne de chargement.csv demandée : par identifiant, sinon la dernière pour cette date."""
    # COMPLÉTEZ


def compter_niveaux(log_path: Path, id_execution: str) -> dict:
    """Nombre de lignes [WARN] et [ERROR] écrites par CETTE exécution.

    Indice : la ligne « Début de l'ETL ... (exécution <id>) » ouvre le bloc de l'exécution,
    la ligne « Début de l'ETL » suivante le ferme.
    """
    # COMPLÉTEZ
    return {"WARN": 0, "ERROR": 0}


def indicateurs(run: pd.Series, historique: pd.DataFrame, path_input: Path,
                path_output: Path, log_path: Path) -> pd.DataFrame:
    """Tableau (Indicateur, Valeur). Minimum : statut, durée, forums traités, lignes lues,
    lignes après transformation, lignes chargées, total cumulé de posts, nb WARN et ERROR,
    forums sans nouvelle ligne."""
    # COMPLÉTEZ


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--id-execution")
    g.add_argument("--date-extraction")
    p.add_argument("--path-input", default="../data")
    p.add_argument("--path-output", default="../partie1-2_etl/output")
    p.add_argument("--log-path", default="../partie1-2_etl/log/etl.log")
    a = p.parse_args()

    out = Path(a.path_output)
    chargement = pd.read_csv(out / "chargement.csv", dtype=str)
    historique = pd.read_csv(out / "historique_chargement.csv", dtype={"id_execution": str})
    run = choisir_execution(chargement, a.id_execution, a.date_extraction)
    table = indicateurs(run, historique, Path(a.path_input), out, Path(a.log_path))

    # COMPLÉTEZ : écrire rapport_<date_extraction>.html
    # (table.to_html(index=False) dans une page HTML minimale, statut et message d'erreur en tête,
    #  puis l'historique des exécutions de la même date en bonus)


if __name__ == "__main__":
    main()
