# Fiche de mission · kanhonou.armel

Cette fiche est la vôtre : les paramètres changent d'un étudiant à l'autre, et vos données aussi (lot 04).
Un code recopié chez un voisin donnera donc des réponses fausses. Le sujet commun est dans [SUJET.md](SUJET.md).

## Votre pathologie

| | |
|---|---|
| Pathologie | **accident vasculaire cérébral** (code court `avc`) |
| Abréviation | AVC |
| Formes à reconnaître dans les textes | « accident vasculaire cérébral », « AVC », « infarctus cérébral » |
| Diagnostics codés (CIM-10) | codes commençant par I63 ou I64 |

## Partie A · vos deux chiffres (A7)

- Nombre de comptes rendus en vigueur de type LOINC **11506-3** (Compte rendu d'hospitalisation).
- Âge moyen des comptes rendus en vigueur du service **Urgences**.

## Partie B · votre DAG

- Votre DAG tourne **tous les jours à 5 h 45** (heure de Paris) et traite **l'export de la veille** : l'exécution du 1er décembre à 5 h 45 traite l'export du 30 novembre.
- Il doit traiter exactement les cinq exports, du 30 novembre au 4 décembre 2026, puis s'arrêter.
- En cas d'échec d'une tâche : **2 nouvelles tentatives**, espacées de **10 secondes**.
- Porte qualité : le flux s'arrête si plus de **20 %** des lignes d'un export sont rejetées.
- Une fois les cinq jours passés, rejouez l'exécution qui traite l'export du **jeudi 3 décembre**.

## Partie C · votre index et vos requêtes

- Nom de votre index : `cr_avc`
- Ligne de synonymes : `accident vasculaire cérébral, avc, infarctus cérébral`
- Requête Q3 : service **Urgences**, comptes rendus datés du **2026-12-03** ou après.
- Phrase à analyser : « L'exacerbation de la bronchopneumopathie a été traitée »

## Vos questions rédigées

Elles sont dans `rendu/REPONSES.md`. Elles portent sur vos données : patient P0121, documents
CR30801 et CR95072.
