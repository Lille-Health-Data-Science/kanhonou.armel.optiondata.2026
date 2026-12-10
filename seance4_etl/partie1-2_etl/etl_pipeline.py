"""Pipeline ETL incrémental des forums Reddit : la fonction etl() orchestre les étapes."""
from datetime import datetime
from pathlib import Path

import pandas as pd

from etl_functions import extract_data, load_data, transform_data
from log_functions import get_logger


def ajouter_lignes(fichier: Path, lignes: list[dict]) -> None:
    """Ajoute des lignes à un CSV de suivi, sans jamais écraser l'existant."""
    if not lignes:
        return
    fichier.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(lignes).to_csv(fichier, mode="a", header=not fichier.exists(), index=False)


def etl(date_extraction: str, path_input: str = "../data", path_output: str = "output",
        log_path: str = "log/etl.log") -> dict:
    logger = get_logger(log_path)

    # Identifiant de l'exécution, horodaté à la milliseconde
    debut = datetime.now()
    id_execution = debut.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

    statut, message_erreur = "succès", ""
    lignes_lues, nouveaux = {}, {}
    nb_lues = nb_transformees = nb_chargees = 0

    try:
        # 1. Log : démarrage de l'ETL
        logger.info(f"Début de l'ETL pour {date_extraction} (exécution {id_execution})")

        # 2. Extraction
        brut, lignes_lues = extract_data(Path(path_input) / date_extraction, date_extraction, logger)
        nb_lues = len(brut)

        # 3. Transformation
        propre = transform_data(brut)
        nb_transformees = len(propre)

        # 4. Chargement
        nouveaux = load_data(propre, Path(path_output) / "posts_reddit.csv")
        nb_chargees = sum(nouveaux.values())

        # 5. WARN pour chaque forum qui n'apporte aucune ligne nouvelle
        for forum in lignes_lues:
            if nouveaux.get(forum, 0) == 0:
                logger.warning(f"Aucune ligne nouvelle pour le forum {forum}")

        # 6. Log : fin de l'ETL
        logger.info(f"Fin de l'ETL pour {date_extraction} : {nb_chargees} nouvelles lignes")

    except Exception as e:
        statut, message_erreur = "erreur", str(e)
        logger.error(f"Échec de l'ETL pour {date_extraction} : {e}")

    finally:
        fin = datetime.now()
        sortie = Path(path_output)
        # Une ligne par exécution
        ajouter_lignes(sortie / "chargement.csv", [{
            "id_execution": id_execution,
            "date_extraction": date_extraction,
            "date_debut": debut.strftime("%Y-%m-%d %H:%M:%S"),
            "date_fin": fin.strftime("%Y-%m-%d %H:%M:%S"),
            "duree_secondes": round((fin - debut).total_seconds(), 3),
            "statut": statut,
            "message_erreur": message_erreur,
            "nb_lignes_lues": nb_lues,
            "nb_lignes_transformees": nb_transformees,
            "nb_lignes_chargees": nb_chargees,
        }])
        # Une ligne par forum
        ajouter_lignes(sortie / "historique_chargement.csv", [{
            "id_execution": id_execution,
            "date_extraction": date_extraction,
            "forum": forum,
            "nb_lignes_lues": n,
            "nb_lignes_chargees": nouveaux.get(forum, 0),
        } for forum, n in lignes_lues.items()])

    return {"id_execution": id_execution, "statut": statut, "nouvelles_lignes": nb_chargees}


if __name__ == "__main__":
    # Chargement complet : les 8 dates dans l'ordre, puis une date absente pour tracer une erreur
    for d in ["2026-01-03", "2026-01-04", "2026-01-05", "2026-01-06",
              "2026-01-07", "2026-01-08", "2026-01-09", "2026-01-10", "2026-01-11"]:
        etl(d)
