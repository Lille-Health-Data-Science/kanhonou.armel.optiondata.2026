"""Partie A · FHIR : lire les exports du jour et en tirer des comptes rendus propres.

Lancer :  python a_fhir.py            (affiche le bilan des cinq jours et l'enregistre dans rendu/reponses.json)
Ce fichier n'utilise que la bibliothèque standard : il est aussi importé par le DAG de la partie B.
"""
import base64
import json
from datetime import date

from commun import DONNEES, JOURS, enregistrer

# A7 : deux paramètres de VOTRE fiche MISSION.md
TYPE_SUIVI = "11506-3"   # le code LOINC du type de document à compter
SERVICE_SUIVI = "Urgences"  # le service dont on veut l'âge moyen


def charger_patients() -> dict:
    """Référentiel des patients : {"P0001": {"sexe": "F" ou "M", "naissance": date(1950, 3, 12)}, ...}."""
    patients = {}
    for ligne in (DONNEES / "referentiel" / "Patient.ndjson").read_text(encoding="utf-8").splitlines():
        r = json.loads(ligne)
        sexe = {"female": "F", "male": "M"}.get(r.get("gender"))
        patients[r["id"]] = {"sexe": sexe, "naissance": date.fromisoformat(r["birthDate"])}
    return patients


def texte_du_document(ressource: dict):
    """Le texte du compte rendu (pièce jointe en base64, encodée en UTF-8), ou None s'il n'y en a pas."""
    contenu = ressource.get("content") or []
    if not contenu:
        return None
    data = (contenu[0].get("attachment") or {}).get("data")
    if not data:
        return None
    texte = base64.b64decode(data).decode("utf-8")
    return texte if texte.strip() else None


def age_a_la_date(naissance: date, jour: date) -> int:
    """Âge en années révolues à la date du document."""
    # on retire 1 si l'anniversaire de l'année n'est pas encore passé à la date du document
    return jour.year - naissance.year - ((jour.month, jour.day) < (naissance.month, naissance.day))


def aplatir(ressource: dict, patients: dict) -> dict:
    """Une DocumentReference valide → un dictionnaire à plat, prêt à indexer.

    Clés attendues : id, patient_id, service, type_code, date, age, sexe, texte, remplace
    (remplace : identifiant du document remplacé, « CR12345 », ou None).
    """
    patient_id = ressource["subject"]["reference"].split("/")[-1]
    patient = patients[patient_id]
    remplace = None
    for lien in ressource.get("relatesTo") or []:
        if lien.get("code") == "replaces":
            remplace = lien["target"]["reference"].split("/")[-1]
    return {
        "id": ressource["id"],
        "patient_id": patient_id,
        "service": ressource["context"]["practiceSetting"]["text"],
        "type_code": ressource["type"]["coding"][0]["code"],
        "date": ressource["date"],
        "age": age_a_la_date(patient["naissance"], date.fromisoformat(ressource["date"][:10])),
        "sexe": patient["sexe"],
        "texte": texte_du_document(ressource),
        "remplace": remplace,
    }


def lire_jour(jour: str, patients: dict = None) -> dict:
    """Lit donnees/export/<jour>/DocumentReference.ndjson et applique les règles R1 à R5 du sujet.

    Retourne {"jour", "documents": [...], "rejets": [{"ligne", "id", "motif"}], "compteurs": {...}}.
    Motifs de rejet : "json", "patient_inconnu", "texte_absent".
    """
    patients = patients or charger_patients()
    documents, rejets, vus = [], [], set()
    c = {"lignes": 0, "json": 0, "annules": 0, "patient_inconnu": 0, "texte_absent": 0, "doublons": 0,
         "valides": 0, "remplacements": 0}
    fichier = DONNEES / "export" / jour / "DocumentReference.ndjson"
    for n, ligne in enumerate(fichier.read_text(encoding="utf-8").splitlines(), start=1):
        if not ligne.strip():
            continue
        c["lignes"] += 1
        # R1 : JSON invalide
        try:
            r = json.loads(ligne)
        except json.JSONDecodeError:
            c["json"] += 1
            rejets.append({"ligne": n, "id": None, "motif": "json"})
            continue
        doc_id = r.get("id")
        # R2 : document annulé (ignoré, ce n'est pas un rejet)
        if r.get("status") == "entered-in-error":
            c["annules"] += 1
            continue
        # R3 : patient absent du référentiel
        patient_id = ((r.get("subject") or {}).get("reference") or "").split("/")[-1]
        if patient_id not in patients:
            c["patient_inconnu"] += 1
            rejets.append({"ligne": n, "id": doc_id, "motif": "patient_inconnu"})
            continue
        # R4 : pas de pièce jointe ou texte vide
        if texte_du_document(r) is None:
            c["texte_absent"] += 1
            rejets.append({"ligne": n, "id": doc_id, "motif": "texte_absent"})
            continue
        # R5 : doublon dans le fichier (on garde la première occurrence)
        if doc_id in vus:
            c["doublons"] += 1
            continue
        vus.add(doc_id)
        doc = aplatir(r, patients)
        documents.append(doc)
        c["valides"] += 1
        if doc["remplace"]:                       # R6 : le document en remplace un autre
            c["remplacements"] += 1
    return {"jour": jour, "documents": documents, "rejets": rejets, "compteurs": c}


def bilan():
    """Enchaîne les cinq jours, applique les remplacements (R6) et enregistre les réponses de la partie A."""
    patients = charger_patients()
    base = {}                                    # les documents en vigueur, par identifiant
    remplaces = set()                            # tous les documents remplacés depuis le début
    reponses = {"jours": {}}
    print(f"{'jour':<12}{'lignes':>7}{'json':>6}{'annulés':>8}{'pat. inc.':>10}{'sans texte':>11}{'doublons':>9}"
          f"{'valides':>8}{'rempl.':>7}{'en vigueur':>11}")
    for jour in JOURS:
        resultat = lire_jour(jour, patients)
        for doc in resultat["documents"]:
            base[doc["id"]] = doc
            if doc["remplace"]:
                remplaces.add(doc["remplace"])
        for doc_id in remplaces:                 # R6 : un document remplacé sort des comptes rendus en vigueur
            base.pop(doc_id, None)
        c = resultat["compteurs"]
        reponses["jours"][jour] = {**c, "en_vigueur": len(base)}
        print(f"{jour:<12}{c['lignes']:>7}{c['json']:>6}{c['annules']:>8}{c['patient_inconnu']:>10}"
              f"{c['texte_absent']:>11}{c['doublons']:>9}{c['valides']:>8}{c['remplacements']:>7}{len(base):>11}")
    finals = list(base.values())
    reponses["documents"] = len(finals)
    reponses["patients"] = len({d["patient_id"] for d in finals})
    reponses["age_moyen"] = round(sum(d["age"] for d in finals) / len(finals), 2)
    reponses["femmes"] = sum(d["sexe"] == "F" for d in finals)
    # A7 : parmi les comptes rendus en vigueur, le nombre de documents de votre type (TYPE_SUIVI)
    #      et l'âge moyen, arrondi à 2 décimales, de ceux de votre service (SERVICE_SUIVI)
    reponses["documents_du_type"] = sum(d["type_code"] == TYPE_SUIVI for d in finals)
    du_service = [d["age"] for d in finals if d["service"] == SERVICE_SUIVI]
    reponses["age_moyen_du_service"] = round(sum(du_service) / len(du_service), 2) if du_service else None
    enregistrer("A", reponses)
    return finals


if __name__ == "__main__":
    bilan()