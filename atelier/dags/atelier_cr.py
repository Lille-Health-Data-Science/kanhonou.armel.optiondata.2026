"""Partie B · Airflow : le flux quotidien des comptes rendus.

extraire (partie A) → valider (porte qualité) → indexer (OpenSearch, rejouable) → controler (journal)

Les réglages (horaire, jour traité, dates, retries, seuil) sont ceux de VOTRE fiche MISSION.md.
Secours si l'interface d'Airflow ne répond pas :  python dags/atelier_cr.py   (exécute les cinq jours dans le terminal)
"""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pendulum
from airflow.sdk import dag, task
from airflow.timetables.trigger import CronTriggerTimetable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import a_fhir                                                                    # noqa: E402
from commun import (INDEX_BRUT, JOURS, MAPPING_BRUT, RENDU, REPRISE, SERVICES, TRAVAIL,    # noqa: E402
                    client, ecrire_ndjson, lire_ndjson)

PARIS = "Europe/Paris"
SOURCE = "mes_donnees"       # mettre "reprise" si votre partie A ne fonctionne pas (voir SUJET.md)
SEUIL_REJETS = 0.20          # B1 : plus de 20 % de lignes rejetées → le flux s'arrête


def jour_traite(logical_date) -> str:
    """Le jour d'export traité par une exécution, au format AAAA-MM-JJ (heure de Paris)."""
    # L'exécution du 1er décembre à 5 h 45 (heure de Paris) traite l'export de la veille, le 30 novembre
    quand = pendulum.instance(logical_date).in_timezone(PARIS)
    return quand.subtract(days=1).format("YYYY-MM-DD")


def alerter(context):
    """Appelée quand une tâche échoue définitivement (après ses retries)."""
    ti = context["ti"]
    message = f"ALERTE {datetime.now():%Y-%m-%d %H:%M:%S} · {ti.dag_id}.{ti.task_id} : {context.get('exception')}"
    print(message)
    RENDU.mkdir(parents=True, exist_ok=True)
    with open(RENDU / "alertes.log", "a", encoding="utf-8") as f:
        f.write(message + "\n")


# B3 : planification (horaire de votre fiche, fuseau de Paris), start_date et end_date pour traiter exactement
#      les cinq exports, rattrapage des exécutions passées, une seule exécution à la fois,
#      retries, délai entre deux essais et alerte en cas d'échec définitif.
@dag(dag_id="atelier_cr",
     # tous les jours à 5 h 45, heure de Paris
     schedule=CronTriggerTimetable("45 5 * * *", timezone=PARIS),
     # 1re exécution le 1er décembre à 5 h 45 (export du 30 novembre),
     # dernière le 5 décembre à 5 h 45 (export du 4 décembre) : exactement cinq exécutions
     start_date=pendulum.datetime(2026, 12, 1, tz=PARIS),
     end_date=pendulum.datetime(2026, 12, 5, 23, 59, tz=PARIS),
     catchup=True,                 # rattrape les exécutions passées
     max_active_runs=1,            # une seule exécution à la fois, dans l'ordre
     default_args={"retries": 2, "retry_delay": timedelta(seconds=10), "on_failure_callback": alerter},
     tags=["atelier"])
def atelier_cr():

    @task
    def extraire(logical_date=None) -> str:
        """Écrit travail/<jour>/documents.ndjson, rejets.ndjson et compteurs.json ; renvoie le jour (XCom léger)."""
        jour = jour_traite(logical_date)
        if SOURCE == "reprise":
            resultat = json.loads((REPRISE / "jours" / f"{jour}.json").read_text(encoding="utf-8"))
        else:
            resultat = a_fhir.lire_jour(jour)
        ecrire_ndjson(TRAVAIL / jour / "documents.ndjson", resultat["documents"])
        ecrire_ndjson(TRAVAIL / jour / "rejets.ndjson", resultat["rejets"])
        (TRAVAIL / jour / "compteurs.json").write_text(json.dumps(resultat["compteurs"]))
        print(jour, resultat["compteurs"])
        return jour

    @task
    def valider(jour: str) -> str:
        """Porte qualité : trop de rejets, ou un document non conforme au schéma, et le flux s'arrête."""
        import pandas as pd
        import pandera.pandas as pa

        c = json.loads((TRAVAIL / jour / "compteurs.json").read_text())
        df = pd.DataFrame(lire_ndjson(TRAVAIL / jour / "documents.ndjson"))
        # (1) porte qualité : part de lignes rejetées
        rejetees = c["json"] + c["patient_inconnu"] + c["texte_absent"]
        part = rejetees / c["lignes"] if c["lignes"] else 0
        print(f"{jour} : {rejetees} lignes rejetées sur {c['lignes']} ({part:.1%})")
        if part > SEUIL_REJETS:
            raise ValueError(f"Porte qualité : {part:.1%} de lignes rejetées le {jour} (seuil {SEUIL_REJETS:.0%})")

        # (2) schéma Pandera des documents valides
        schema = pa.DataFrameSchema({
            "id": pa.Column(str, unique=True),
            "patient_id": pa.Column(str, pa.Check.str_matches(r"^P\d{4}$")),
            "service": pa.Column(str, pa.Check.isin(SERVICES)),
            "date": pa.Column(str, pa.Check(lambda s: pd.to_datetime(s, utc=True).dt.tz_convert(PARIS)
                                            .dt.strftime("%Y-%m-%d") == jour)),
            "age": pa.Column(int, pa.Check.in_range(0, 120)),
            "sexe": pa.Column(str, pa.Check.isin(["F", "M"])),
            "texte": pa.Column(str, pa.Check(lambda s: s.str.strip().str.len() > 0)),
        })
        schema.validate(df, lazy=True)
        print(f"{jour} : {len(df)} documents conformes au schéma Pandera")
        return jour

    @task
    def indexer(jour: str) -> str:
        """Charge les documents du jour dans l'index brut. Rejouer un jour ne doit rien changer à l'index."""
        from opensearchpy import helpers

        os_ = client()
        if not os_.indices.exists(index=INDEX_BRUT):
            os_.indices.create(index=INDEX_BRUT, body=MAPPING_BRUT)
        documents = lire_ndjson(TRAVAIL / jour / "documents.ndjson")
        # Tous les documents remplacés connus à ce jour, y compris par des exports POSTÉRIEURS au jour traité :
        # lors d'un rejeu, un document du jour peut avoir été remplacé depuis, il ne doit pas réapparaître.
        remplaces = set()
        for fichier in TRAVAIL.glob("*/documents.ndjson"):
            remplaces |= {d["remplace"] for d in lire_ndjson(fichier) if d["remplace"]}

        # _id = identifiant du compte rendu : réindexer le même document l'écrase au lieu de le dupliquer
        actions = [{"_op_type": "index", "_index": INDEX_BRUT, "_id": d["id"], "_source": d}
                   for d in documents if d["id"] not in remplaces]
        actions += [{"_op_type": "delete", "_index": INDEX_BRUT, "_id": doc_id} for doc_id in sorted(remplaces)]
        ok, erreurs = helpers.bulk(os_, actions, chunk_size=500, raise_on_error=False)
        # une suppression d'un document déjà absent (404) n'est pas une erreur
        vraies_erreurs = [e for e in erreurs if list(e.values())[0].get("status") != 404]
        if vraies_erreurs:
            raise RuntimeError(f"Erreurs d'indexation : {vraies_erreurs[:3]}")
        os_.indices.refresh(index=INDEX_BRUT)
        print(f"{jour} : {len(actions)} opérations, {len(remplaces)} documents remplacés retirés")
        return jour

    @task
    def controler(jour: str, ti=None, run_id=None):
        """Compare l'index à ce que disent les fichiers, puis écrit une ligne dans rendu/controles.ndjson."""
        os_ = client()
        os_.indices.refresh(index=INDEX_BRUT)
        total = os_.count(index=INDEX_BRUT)["count"]
        # Attendu : tous les documents valides déjà extraits, moins ceux qui ont été remplacés
        ids, remplaces = set(), set()
        for fichier in sorted(TRAVAIL.glob("*/documents.ndjson")):
            for d in lire_ndjson(fichier):
                ids.add(d["id"])
                if d["remplace"]:
                    remplaces.add(d["remplace"])
        attendu = len(ids - remplaces)
        c = json.loads((TRAVAIL / jour / "compteurs.json").read_text())
        ligne = {"jour": jour, "run_id": run_id, "essai": ti.try_number, "source": SOURCE,
                 "lignes": c["lignes"], "valides": c["valides"], "remplacements": c["remplacements"],
                 "total_index": total, "attendu": attendu, "ecrit_le": datetime.now().isoformat(timespec="seconds")}
        RENDU.mkdir(parents=True, exist_ok=True)
        with open(RENDU / "controles.ndjson", "a", encoding="utf-8") as f:
            f.write(json.dumps(ligne, ensure_ascii=False) + "\n")
        print(ligne)
        if total != attendu:
            raise ValueError(f"Contrôle en échec le {jour} : {total} documents dans l'index, {attendu} attendus")

    controler(indexer(valider(extraire())))


le_dag = atelier_cr()

if __name__ == "__main__":
    # Secours sans l'interface :  python dags/atelier_cr.py               les cinq exécutions, dans l'ordre
    #                             python dags/atelier_cr.py 2026-12-02    seulement l'exécution lancée ce jour-là
    EXECUTIONS = [pendulum.datetime(2026, 12, j, 5, 45, tz=PARIS) for j in range(1, 6)]   # B6
    for quand in EXECUTIONS:
        if not sys.argv[1:] or quand.format("YYYY-MM-DD") in sys.argv[1:]:
            le_dag.test(logical_date=quand)