"""Partie C · OpenSearch : un index adapté au français médical, puis les requêtes de votre fiche de mission.

Lancer :  python c_recherche.py       (crée l'index, exécute vos requêtes, enregistre les résultats)
Si votre partie B n'a pas rempli l'index brut :  python reprise/charger_reprise.py   puis relancez ce script.
"""
from commun import INDEX_BRUT, client, enregistrer

# C1 : les paramètres de VOTRE fiche MISSION.md
INDEX_FR = "cr_avc"
NOM = "accident vasculaire cérébral"
ABREVIATION = "AVC"
SYNONYMES = ["accident vasculaire cérébral, avc, infarctus cérébral"]
SERVICE = "Urgences"
DATE_SEUIL = "2026-12-03"
PHRASE = "L'exacerbation de la bronchopneumopathie a été traitée"
PARIS = "Europe/Paris"

# C2 : réglages et mapping de l'index (voir le sujet : analyseurs fr_medical et fr_medical_recherche)
REGLAGES = {
    "settings": {"number_of_shards": 1, "number_of_replicas": 0, "analysis": {
        "filter": {
            "elision_fr": {"type": "elision", "articles_case": True,
                           "articles": ["l", "m", "t", "qu", "n", "s", "j", "d", "c",
                                        "jusqu", "quoiqu", "lorsqu", "puisqu"]},
            "stop_fr": {"type": "stop", "stopwords": "_french_"},
            "racine_fr": {"type": "stemmer", "language": "light_french"},
            "synonymes_fr": {"type": "synonym_graph", "synonyms": SYNONYMES},
        },
        "analyzer": {
            # à l'indexation : élision, minuscules, mots vides, accents, racine
            "fr_medical": {"type": "custom", "tokenizer": "standard",
                           "filter": ["elision_fr", "lowercase", "stop_fr", "asciifolding", "racine_fr"]},
            # à la recherche : le même, avec les synonymes juste après les minuscules
            "fr_medical_recherche": {"type": "custom", "tokenizer": "standard",
                                     "filter": ["elision_fr", "lowercase", "synonymes_fr", "stop_fr",
                                                "asciifolding", "racine_fr"]},
        },
    }},
    "mappings": {"properties": {
        "id": {"type": "keyword"}, "patient_id": {"type": "keyword"}, "service": {"type": "keyword"},
        "type_code": {"type": "keyword"}, "sexe": {"type": "keyword"}, "remplace": {"type": "keyword"},
        "statut": {"type": "keyword"},
        "date": {"type": "date"}, "age": {"type": "integer"},
        "texte": {"type": "text", "analyzer": "fr_medical", "search_analyzer": "fr_medical_recherche"},
    }},
}

# C3 : les requêtes (corps JSON complets, clé "query" comprise). Voir le sujet pour l'énoncé de chacune.
Q1 = {"query": {"match": {"texte": NOM}}}                       # au moins un mot de la forme longue
Q2 = {"query": {"match_phrase": {"texte": NOM}}}                # l'expression exacte
Q3 = {"query": {"bool": {                                       # filter : ne modifie pas le score
    "must": [{"match_phrase": {"texte": NOM}}],
    "filter": [{"term": {"service": SERVICE}},
               {"range": {"date": {"gte": DATE_SEUIL, "time_zone": PARIS}}}],
}}}
Q4 = {"query": {"match": {"texte": ABREVIATION}}}
Q5 = {"size": 0,
      "query": {"match_phrase": {"texte": NOM}},
      "aggs": {
          "par_service": {"terms": {"field": "service"}},
          "age_moyen": {"avg": {"field": "age"}},
          "patients": {"cardinality": {"field": "patient_id"}},
          "par_jour": {"date_histogram": {"field": "date", "calendar_interval": "day", "time_zone": PARIS}},
      }}
Q6 = {"size": 1,
      "query": {"match_phrase": {"texte": NOM}},
      "sort": [{"date": {"order": "desc"}}, {"id": {"order": "asc"}}]}


def creer_index_fr(os_):
    """(Re)crée INDEX_FR avec vos réglages et y recopie les documents de l'index brut."""
    if os_.indices.exists(index=INDEX_FR):
        os_.indices.delete(index=INDEX_FR)
    os_.indices.create(index=INDEX_FR, body=REGLAGES)
    os_.reindex(body={"source": {"index": INDEX_BRUT}, "dest": {"index": INDEX_FR}},
                wait_for_completion=True, refresh=True)
    os_.indices.refresh(index=INDEX_FR)
    return os_.count(index=INDEX_FR)["count"]


def executer():
    os_ = client()
    r = {"index_fr": INDEX_FR, "documents_brut": os_.count(index=INDEX_BRUT)["count"],
         "documents_fr": creer_index_fr(os_)}
    r["analyse"] = [t["token"] for t in os_.indices.analyze(
        index=INDEX_FR, body={"analyzer": "fr_medical", "text": PHRASE})["tokens"]]
    r["analyse_recherche"] = [t["token"] for t in os_.indices.analyze(
        index=INDEX_FR, body={"analyzer": "fr_medical_recherche", "text": ABREVIATION})["tokens"]]
    r["q1"] = os_.count(index=INDEX_BRUT, body=Q1)["count"]
    r["q2"] = os_.count(index=INDEX_BRUT, body=Q2)["count"]
    r["q3"] = os_.count(index=INDEX_BRUT, body=Q3)["count"]
    r["q4_brut"] = os_.count(index=INDEX_BRUT, body=Q4)["count"]
    r["q4_fr"] = os_.count(index=INDEX_FR, body=Q4)["count"]
    q5 = os_.search(index=INDEX_FR, body=Q5)
    a = q5["aggregations"]
    r["q5_total"] = q5["hits"]["total"]["value"]
    r["q5_service_tete"] = a["par_service"]["buckets"][0]["key"]
    r["q5_service_tete_n"] = a["par_service"]["buckets"][0]["doc_count"]
    r["q5_age_moyen"] = round(a["age_moyen"]["value"], 1)
    r["q5_patients"] = a["patients"]["value"]
    r["q5_par_jour"] = {b["key_as_string"][:10]: b["doc_count"] for b in a["par_jour"]["buckets"]}
    r["q6_id"] = os_.search(index=INDEX_FR, body=Q6)["hits"]["hits"][0]["_source"]["id"]
    r["requetes"] = {"Q1": Q1, "Q2": Q2, "Q3": Q3, "Q4": Q4, "Q5": Q5, "Q6": Q6}
    enregistrer("C", r)


if __name__ == "__main__":
    executer()