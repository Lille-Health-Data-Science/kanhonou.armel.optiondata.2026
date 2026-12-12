"""Partie D · EDS-NLP et cohorte : qui a vraiment la pathologie, et qui n'est pas codé ?

Lancer :  python d_cohorte.py
"""
import csv

from opensearchpy import helpers

from commun import DONNEES, INDEX_BRUT, REPRISE, client, enregistrer, lire_ndjson

SOURCE = "mes_donnees"        # mettre "reprise" si l'index brut vient de reprise/charger_reprise.py
# D1 : les paramètres de VOTRE fiche MISSION.md
PATHOLOGIE = "avc"
FORMES = ["accident vasculaire cérébral", "AVC", "infarctus cérébral"]
PREFIXES_CIM10 = ["I63", "I64"]
INDEX_FR = "cr_avc"
SERVICE = "Urgences"
ORDRE = ["affirme", "nie", "familial", "hypothese"]      # priorité pour le statut d'un compte rendu


def construire_nlp():
    """Le pipeline EDS-NLP : phrases, normalisation, repérage des formes, négation, famille, hypothèse."""
    import edsnlp
    import edsnlp.pipes as eds

    nlp = edsnlp.blank("eds")
    nlp.add_pipe(eds.sentences())                                   # découpage en phrases
    nlp.add_pipe(eds.normalizer())                                  # minuscules, accents, ponctuation
    nlp.add_pipe(eds.matcher(terms={PATHOLOGIE: FORMES}, attr="NORM"))   # repérage des formes
    nlp.add_pipe(eds.negation())                                    # « pas d'AVC »
    nlp.add_pipe(eds.family())                                      # « mère : AVC »
    nlp.add_pipe(eds.hypothesis())                                  # « suspicion d'AVC »
    return nlp


def statut(nlp, texte: str) -> str:
    """« affirme », « nie », « familial », « hypothese » ou « absent » (règle de priorité : voir le sujet)."""
    mentions = set()
    for e in nlp(texte).ents:
        if e._.negation:
            mentions.add("nie")
        elif e._.family:
            mentions.add("familial")
        elif e._.hypothesis:
            mentions.add("hypothese")
        else:
            mentions.add("affirme")
    for s in ORDRE:                     # le premier statut présent dans l'ordre affirme, nie, familial, hypothese
        if s in mentions:
            return s
    return "absent"


def executer():
    os_ = client()
    documents = [h["_source"] for h in helpers.scan(os_, index=INDEX_BRUT, query={"query": {"match_all": {}}})]
    nlp = construire_nlp()
    statuts = {d["id"]: statut(nlp, d["texte"]) for d in documents}
    r = {"documents": len(documents)}
    r["statuts"] = {s: sum(v == s for v in statuts.values()) for s in ["affirme", "nie", "familial", "hypothese", "absent"]}

    # Enrichir l'index : le statut devient un champ sur lequel on filtre
    actions = ({"_op_type": "update", "_index": INDEX_FR, "_id": doc_id, "doc": {"statut": s}}
               for doc_id, s in statuts.items())
    helpers.bulk(os_, actions, chunk_size=500)
    os_.indices.refresh(index=INDEX_FR)
    r["affirmes_service"] = os_.count(index=INDEX_FR, body={"query": {"bool": {"filter": [
        {"term": {"statut": "affirme"}}, {"term": {"service": SERVICE}}]}}})["count"]

    # Évaluer contre les 40 comptes rendus relus par un médecin
    base = REPRISE if SOURCE == "reprise" else DONNEES
    nom = f"annotations_{PATHOLOGIE}.csv" if SOURCE == "reprise" else "annotations.csv"
    with open(base / nom, encoding="utf-8") as f:
        annotations = {l["id"]: l["pathologie_presente"] == "oui" for l in csv.DictReader(f, delimiter=";")}
    def precision_rappel(predit):
        """predit(id) -> bool ; comparaison avec la relecture du médecin sur les documents annotés."""
        ids = [i for i in annotations if i in statuts]
        vp = sum(predit(i) and annotations[i] for i in ids)
        fp = sum(predit(i) and not annotations[i] for i in ids)
        fn = sum(not predit(i) and annotations[i] for i in ids)
        precision = round(vp / (vp + fp), 3) if vp + fp else 0.0
        rappel = round(vp / (vp + fn), 3) if vp + fn else 0.0
        return precision, rappel

    r["mot_cle_precision"], r["mot_cle_rappel"] = precision_rappel(lambda i: statuts[i] != "absent")
    r["nlp_precision"], r["nlp_rappel"] = precision_rappel(lambda i: statuts[i] == "affirme")

    # Cohorte : patients avec au moins un compte rendu affirmé, et parmi eux ceux sans diagnostic codé
    conditions = lire_ndjson(base / "referentiel" / "Condition.ndjson")
    affirmes = {d["patient_id"] for d in documents if statuts[d["id"]] == "affirme"}
    codes = set()
    for c in conditions:
        verif = c.get("verificationStatus", {}).get("coding", [{}])[0].get("code")
        code = c.get("code", {}).get("coding", [{}])[0].get("code", "")
        if verif == "confirmed" and code.startswith(tuple(PREFIXES_CIM10)):
            codes.add(c["subject"]["reference"].split("/")[-1])
    non_codes = affirmes - codes
    r["patients_affirmes"] = len(affirmes)
    r["patients_non_codes"] = len(non_codes)
    r["taux_non_codes"] = round(len(non_codes) / len(affirmes), 3) if affirmes else 0.0
    r["liste_non_codes"] = sorted(non_codes)
    enregistrer("D", r)


if __name__ == "__main__":
    executer()