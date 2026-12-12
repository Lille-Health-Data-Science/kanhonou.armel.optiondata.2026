# Réponses rédigées · kanhonou.armel

Répondez sous chaque question, en quelques lignes. Ne modifiez pas les titres.

## A-1 · Recherche FHIR

Écrivez la requête de recherche FHIR (la ligne `GET ...`) qui renverrait, sur un serveur FHIR R4, les
DocumentReference du patient **P0121**, de type LOINC **11506-3**
(Compte rendu d'hospitalisation), datés du **2026-12-03** ou après, du plus récent au plus ancien,
par pages de 20.

Réponse : 
Les commandes :

`GET [base]/DocumentReference?patient=Patient/P0121&type=http://loinc.org|11506-3&date=ge2026-12-03&_sort=-date&_count=20`

## A-2 · Deux documents de vos exports

Que deviennent les documents **CR30801** et **CR95072** dans votre traitement, et pourquoi ?
Citez pour chacun la règle du sujet (R1 à R6) et ce que vous avez observé dans la ressource.

Réponse :
- **CR30801** : rejeté par **R3** (`patient_inconnu`). Son `subject.reference` renvoie à P9548, absent du référentiel Patient.
- **CR95072** : valide le 1er décembre, puis remplacé le 4 décembre par CR80918 (`relatesTo` de code `replaces`). Par **R6**, il sort des comptes rendus en vigueur.


## B-1 · Prévoir les exécutions

Votre DAG vient d'être créé, il est en pause. Vous l'activez le **mercredi 2 décembre 2026 à 10 h 00**
(heure de Paris). Quelles exécutions le scheduler lance-t-il aussitôt ? Donnez leur `logical_date` et le jour d'export
que chacune traite. Quand aura lieu l'exécution suivante ?

Réponse :

Avec `catchup=True`, le scheduler lance aussitôt les deux créneaux déjà passés, l'un après l'autre :
- `logical_date` 2026-12-01 05:45 (Paris) → export du 30 novembre ;
- `logical_date` 2026-12-02 05:45 (Paris) → export du 1er décembre.

Exécution suivante : jeudi 3 décembre à 5 h 45 (export du 2 décembre).


## B-2 · Rejouer un jour

Vous avez rejoué l'export du **jeudi 3 décembre** après les cinq jours. Qu'est-ce qui aurait pu changer
dans l'index, et comment votre tâche `indexer` l'évite-t-elle ? Pourquoi les exécutions ne doivent-elles pas tourner
en parallèle ?

Réponse :

Un document du 3 décembre remplacé le 4 aurait pu réapparaître dans l'index. `indexer` rassemble tous les documents remplacés connus dans `travail/`, y compris ceux des jours suivants, ne les indexe pas et les supprime. L'`_id` étant l'identifiant du compte rendu, réindexer écrase au lieu de dupliquer : le total reste à 419.
Pas de parallèle (`max_active_runs=1`) car les jours dépendent les uns des autres (remplacements entre jours, contrôle sur tous les fichiers extraits).

## C-1 · Lire les résultats

(a) Votre analyseur `fr_medical` transforme « L'exacerbation de la bronchopneumopathie a été traitée » en une liste de termes (clé `analyse` de
`rendu/reponses.json`). Expliquez ce qui est arrivé à chaque mot, filtre par filtre.
(b) Expliquez l'écart entre `q4_brut` et `q4_fr`, puis pourquoi `q1` est plus grand que `q2`.

Réponse :

(a) `['exacerb', 'bronchopneumopath', 'a', 'ete', 'trait']` : découpage en mots ; élision de « L' » ; minuscules ; mots vides « de » et « la » supprimés (« a » et « été » ne sont pas dans la liste) ; accents retirés (« été » → « ete ») ; racinisation (« exacerbation » → « exacerb », « bronchopneumopathie » → « bronchopneumopath », « traitée » → « trait »).

(b) `q4_brut` (23) < `q4_fr` (211) : l'index brut ne trouve que le mot « avc » ; dans `cr_avc`, les synonymes étendent « AVC » à « accident vasculaire cérébral » et « infarctus cérébral ».
`q1` (146) > `q2` (32) : `match` accepte un seul des trois mots, `match_phrase` exige les trois côte à côte et dans l'ordre.

## D-1 · Regard critique

(a) Donnez l'identifiant d'un compte rendu de votre corpus que la recherche par mot-clé compte à tort, et recopiez la
phrase en cause. (b) Donnez-en un que EDS-NLP classe mal, si vous en trouvez un, et dites pourquoi.
(c) En cinq lignes : que vérifieriez-vous avant d'utiliser cette cohorte dans une étude, et quelles précautions
imposeraient des données de santé réelles ?

Réponse :

(a) **CR39957** : « Pas d'accident vasculaire cérébral connu. » Négation comptée à tort par le mot-clé.

(b) **CR70578** : « Accident vasculaire cérébral à éliminer. » Classé « affirmé » par EDS-NLP, car « à éliminer » n'est pas reconnu comme une hypothèse.

(c) Évaluer sur plus de 40 documents, avec deux relecteurs. Enrichir les règles d'hypothèse (« à éliminer »). Vérifier pourquoi 16 patients sur 45 ne sont pas codés. Avec des données réelles : pseudonymisation, hébergement HDS, accès limité et tracé, autorisation de l'étude, OpenSearch  est sécurisé.