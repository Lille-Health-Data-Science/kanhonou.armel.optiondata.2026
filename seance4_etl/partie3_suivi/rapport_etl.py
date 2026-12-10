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
    if id_execution:
        choix = chargement[chargement["id_execution"] == id_execution]
    else:
        choix = chargement[chargement["date_extraction"] == date_extraction]
    if choix.empty:
        raise SystemExit("Aucune exécution trouvée dans chargement.csv pour ce critère.")
    return choix.sort_values("id_execution").iloc[-1]


def compter_niveaux(log_path: Path, id_execution: str) -> dict:
    """Nombre de lignes [WARN] et [ERROR] écrites par CETTE exécution.

    Indice : la ligne « Début de l'ETL ... (exécution <id>) » ouvre le bloc de l'exécution,
    la ligne « Début de l'ETL » suivante le ferme.
    """
    niveaux = {"WARN": 0, "ERROR": 0}
    if not log_path.exists():
        return niveaux
    dans_bloc = False
    for ligne in log_path.read_text(encoding="utf-8").splitlines():
        if "Début de l'ETL" in ligne:
            dans_bloc = f"(exécution {id_execution})" in ligne
            continue
        if dans_bloc:
            for niveau in niveaux:
                if f"[{niveau}]" in ligne:
                    niveaux[niveau] += 1
    return niveaux


def indicateurs(run: pd.Series, historique: pd.DataFrame, path_input: Path,
                path_output: Path, log_path: Path) -> pd.DataFrame:
    """Tableau (Indicateur, Valeur). Minimum : statut, durée, forums traités, lignes lues,
    lignes après transformation, lignes chargées, total cumulé de posts, nb WARN et ERROR,
    forums sans nouvelle ligne."""
    hist = historique[historique["id_execution"] == run["id_execution"]]
    sans_nouveau = sorted(hist.loc[hist["nb_lignes_chargees"] == 0, "forum"])
    fichier_posts = path_output / "posts_reddit.csv"
    total = len(pd.read_csv(fichier_posts, usecols=["id_post"])) if fichier_posts.exists() else 0
    niveaux = compter_niveaux(log_path, run["id_execution"])
    lignes = [
        ("Statut", run["statut"]),
        ("Durée (s)", run["duree_secondes"]),
        ("Forums traités", len(hist)),
        ("Lignes lues", run["nb_lignes_lues"]),
        ("Lignes après transformation", run["nb_lignes_transformees"]),
        ("Lignes chargées (nouvelles)", run["nb_lignes_chargees"]),
        ("Total cumulé de posts", total),
        ("Nombre de WARN", niveaux["WARN"]),
        ("Nombre d'ERROR", niveaux["ERROR"]),
        ("Forums sans nouvelle ligne", ", ".join(sans_nouveau) or "aucun"),
    ]
    return pd.DataFrame(lignes, columns=["Indicateur", "Valeur"])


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

    date = run["date_extraction"]
    erreur = run["message_erreur"] if isinstance(run["message_erreur"], str) else ""
    couleur = "#1a7f37" if run["statut"] == "succès" else "#c62828"
    memes = chargement[chargement["date_extraction"] == date]
    par_forum = historique[historique["id_execution"] == run["id_execution"]]
    html = f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Rapport ETL {date}</title>
<style>body{{font-family:sans-serif;margin:2em;max-width:900px}} table{{border-collapse:collapse;margin:1em 0}}
td,th{{border:1px solid #ccc;padding:4px 10px;text-align:left}} th{{background:#f2f2f2}}</style></head>
<body>
<h1>Rapport d'exécution de l'ETL · extraction du {date}</h1>
<p>Exécution <code>{run["id_execution"]}</code> · statut <b style="color:{couleur}">{run["statut"]}</b></p>
{f"<p style='color:#c62828'>Erreur : {erreur}</p>" if erreur else ""}
<h2>Indicateurs</h2>
{table.to_html(index=False)}
<h2>Détail par forum</h2>
{par_forum[["forum", "nb_lignes_lues", "nb_lignes_chargees"]].to_html(index=False) if not par_forum.empty else "<p>Aucun forum lu.</p>"}
<h2>Historique des exécutions pour cette date</h2>
{memes[["id_execution", "statut", "duree_secondes", "nb_lignes_lues", "nb_lignes_chargees"]].to_html(index=False)}
</body></html>"""
    sortie = Path(f"rapport_{date}.html")
    sortie.write_text(html, encoding="utf-8")
    print(f"Rapport écrit : {sortie}")


if __name__ == "__main__":
    main()
