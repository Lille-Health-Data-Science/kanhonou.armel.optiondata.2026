"""Partie 5, cas 2 : aligner des codes locaux sur un référentiel. À lancer depuis partie5_modelisation/ :
python cas2_transcodage.py

Les services saisissent un même acte de plusieurs façons (« Acte A », « Acte Aa », « A »…).
1. Complétez data/transcodage_a_completer.csv : pour chaque code local, le code du référentiel (A, B, C ou D).
   En vrai, cette table est construite à la main puis validée par un expert métier.
2. Complétez transcoder() : joindre les actes à la table de transcodage puis au référentiel.
3. Un code local absent de la table ne doit pas faire planter l'ETL : il est chargé avec id_ref = 0
   (« non mappé ») et signalé par un WARN. Le flux du lendemain contient un tel code.
"""
import logging

import pandas as pd

logging.basicConfig(format="[%(levelname)s] %(message)s", level=logging.INFO)
logger = logging.getLogger("transcodage")


def transcoder(actes: pd.DataFrame, transcodage: pd.DataFrame, referentiel: pd.DataFrame) -> pd.DataFrame:
    """Renvoie les actes avec deux colonnes en plus : code_ref et id_ref (0 si le code local est inconnu)."""
    res = actes.merge(transcodage, on="code_acte_local", how="left")    # code local -> code du référentiel
    res = res.merge(referentiel.rename(columns={"code": "code_ref"}), on="code_ref", how="left")
    inconnus = res.loc[res["id_ref"].isna(), "code_acte_local"].unique()
    for code in inconnus:
        logger.warning(f"Code d'acte local non mappé, chargé avec id_ref = 0 : {code}")
    res["id_ref"] = res["id_ref"].fillna(0).astype(int)
    return res


if __name__ == "__main__":
    transcodage = pd.read_csv("data/transcodage_a_completer.csv")
    referentiel = pd.read_csv("data/referentiel_actes.csv")
    if transcodage["code_ref"].isna().any():
        raise SystemExit("[À FAIRE] Complétez d'abord la colonne code_ref de data/transcodage_a_completer.csv.")
    for fichier in ["data/actes.csv", "data/actes_lendemain.csv"]:
        print(f"--- {fichier}")
        resultat = transcoder(pd.read_csv(fichier), transcodage, referentiel)
        if resultat is None:
            raise SystemExit("[À FAIRE] transcoder() ne renvoie rien : complétez-la.")
        print(resultat.to_string(index=False))
    print("Question : dans OMOP, quelle table joue le rôle de votre table de transcodage ?")
