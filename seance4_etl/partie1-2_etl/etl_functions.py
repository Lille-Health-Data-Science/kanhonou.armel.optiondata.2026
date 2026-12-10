"""Fonctions d'extraction, de transformation et de chargement.

Une fonction = un rôle. Chacune se teste seule dans une console Python.
"""
from pathlib import Path

import pandas as pd

COLONNES_OBLIGATOIRES = {"id_post", "date_heure_post"}
COLONNES_ENTIERES = ["nb_commentaires", "nb_reactions"]


def nom_forum(fichier: Path) -> str:
    """'ADHD_2026-01-06.csv' -> 'ADHD' ; 'forum1.csv' -> 'forum1'."""
    return fichier.stem.split("_")[0]


def lire_csv(fichier: Path, logger) -> pd.DataFrame:
    """Lit un CSV en détectant le séparateur (',' ou ';') sur la ligne d'en-tête."""
    with open(fichier, encoding="utf-8") as f:
        entete = f.readline()
    sep = ";" if entete.count(";") > entete.count(",") else ","
    if sep == ";":
        logger.warning(f"Séparateur ';' détecté et corrigé : {fichier.name}")
    return pd.read_csv(fichier, sep=sep, dtype={"id_post": str})


def extract_data(dossier: Path, date_extraction: str, logger) -> tuple[pd.DataFrame, dict]:
    """Lit tous les CSV d'une extraction.

    Renvoie (données empilées avec les colonnes forum et date_extraction,
             {forum: nombre de lignes lues}).
    """
    if not dossier.is_dir():
        raise FileNotFoundError(f"Dossier d'extraction introuvable : {dossier}")

    fichiers = sorted(dossier.glob("*.csv"))
    if not fichiers:
        logger.warning(f"Aucun fichier CSV dans {dossier}")

    morceaux, lignes_lues = [], {}
    for fichier in fichiers:
        try:
            df = lire_csv(fichier, logger)
        except Exception as e:
            logger.warning(f"Fichier illisible, ignoré : {fichier.name} ({e})")
            continue
        df.columns = df.columns.str.strip().str.lower()
        if not COLONNES_OBLIGATOIRES.issubset(df.columns):
            logger.warning(f"Fichier incomplet (colonnes manquantes), ignoré : {fichier.name}")
            continue
        forum = nom_forum(fichier)
        df["forum"] = forum
        df["date_extraction"] = date_extraction
        morceaux.append(df)
        lignes_lues[forum] = lignes_lues.get(forum, 0) + len(df)
        logger.info(f"{fichier.name} : {len(df)} lignes lues")

    donnees = pd.concat(morceaux, ignore_index=True) if morceaux else pd.DataFrame()
    return donnees, lignes_lues


def transform_data(df: pd.DataFrame) -> pd.DataFrame:
    """Nettoie une extraction (colonnes, types, lignes rejetées, doublons)."""
    if df.empty:
        return df
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
    df["date_heure_post"] = pd.to_datetime(df["date_heure_post"], errors="coerce")
    df = df.dropna(subset=["id_post", "date_heure_post"])
    for col in COLONNES_ENTIERES:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    df = df.sort_values("date_extraction").drop_duplicates("id_post", keep="last")
    return df


def load_data(df: pd.DataFrame, fichier_sortie: Path) -> dict:
    """Fusionne avec posts_reddit.csv s'il existe, dédoublonne sur id_post, réécrit le fichier.

    Renvoie {forum: nombre de posts NOUVEAUX}.
    On garde la ligne de l'extraction la plus récente : ses compteurs sont les plus à jour.
    """
    fichier_sortie = Path(fichier_sortie)
    if fichier_sortie.exists():
        existant = pd.read_csv(fichier_sortie, dtype={"id_post": str})
        existant["date_heure_post"] = pd.to_datetime(existant["date_heure_post"], errors="coerce")
    else:
        existant = pd.DataFrame(columns=df.columns)

    if df.empty:
        return {}

    nouveaux = df[~df["id_post"].isin(existant["id_post"])]
    nb_nouveaux = nouveaux.groupby("forum").size().to_dict()

    morceaux = [d for d in (existant, df) if not d.empty]
    fusion = pd.concat(morceaux, ignore_index=True)
    fusion = fusion.sort_values("date_extraction", kind="stable").drop_duplicates("id_post", keep="last")
    fichier_sortie.parent.mkdir(parents=True, exist_ok=True)
    fusion.to_csv(fichier_sortie, index=False)
    return nb_nouveaux
