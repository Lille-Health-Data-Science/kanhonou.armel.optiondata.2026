# TD – Pipeline ETL incrémental (forums Reddit santé)

M2 Data Science en santé · Université de Lille · TD associé au cours « Entrepôt, ETL et OMOP »
Enseignant : Antoine Teston (antoine.teston@univ-lille.fr)

En 3 heures, vous construisez en Python un pipeline ETL incrémental qui intègre chaque jour des posts de
forums de santé, le rendez traçable, puis lui apprenez à garder l'historique des modifications (SCD type 2).

## Mise en route

Deux façons de travailler, au choix :

**Sur votre poste** (Python 3.10 ou plus) :

```bash
git clone https://github.com/Lille-Health-Data-Science/td-etl-sante.git
cd td-etl-sante
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
python verifier_environnement.py
```

**Sans rien installer** : bouton **Code › Codespaces › Create codespace on main**. L'environnement
(Python 3.12, pandas) s'installe tout seul et `verifier_environnement.py` s'exécute à l'ouverture.

Le TD se fait entièrement en ligne : sujet, données et code sont dans ce dépôt. Travaillez en binôme (un écran
partagé, l'autre relit et note la spécification). Lancez toujours les scripts depuis le dossier de la partie
(`cd partie1-2_etl`) : les chemins sont relatifs (`../data`).

| Dossier | Contenu |
|---|---|
| `data/` | 8 extractions quotidiennes, un CSV par forum ([description](data/README.md)) |
| `partie1-2_etl/` | squelette du pipeline, jeu de test minimal, gabarit de spécification |
| `partie3_suivi/` | squelette du rapport d'exécution HTML |
| `partie4_historisation/` | squelette SCD type 2 et son jeu de test |
| `partie5_modelisation/` | trois cas de modélisation à coder, avec leurs données |

## Objectifs et lien avec le cours

| À la fin du TD, vous savez… | Notion du cours | Partie |
|---|---|---|
| Rédiger la spécification d'un flux et construire un jeu de test minimal dont vous connaissez le résultat | Qualité des données | 1 |
| Coder un ETL incrémental et idempotent (extraction, transformation, chargement) | ETL vs ELT, chargement incrémental, dédoublonnage | 2 |
| Journaliser un traitement (INFO / WARN / ERROR) et tracer chaque exécution | Supervision, traçabilité | 2 et 3 |
| Produire un rapport d'exécution paramétré | Pilotage de l'alimentation | 3 |
| Historiser une dimension (SCD type 2) et l'interroger à une date | Dimensions à évolution lente | 4 |
| Alimenter une dimension, transcoder des codes locaux, calculer une feature | Modélisation, alignement sémantique (OMOP), feature store | 5 |

## Déroulé

| Temps | Durée |
|---|---|
| Rappels du cours | 15 min |
| Partie 1 – Spécifier | 20 min |
| Partie 2 – Développer l'ETL | 50 min |
| Pause | 10 min |
| Partie 3 – Tracer | 35 min |
| Partie 4 – Historiser | 35 min |
| Partie 5 – Modéliser (en Python, correction collective) | 15 min |

Les parties 1 à 3 forment le socle : ne passez à la suivante qu'une fois les valeurs de contrôle retrouvées.

## Contexte et données

Un observatoire régional de santé mentale veut suivre les discussions publiques de 7 forums Reddit. Un robot
dépose chaque jour un fichier par forum ; votre rôle est d'alimenter une table unique et propre,
`posts_reddit.csv`, sans jamais recharger ce qui est déjà présent.

Chaque fichier contient les 1 000 derniers posts du forum au moment de l'extraction : un même post réapparaît
donc d'un jour sur l'autre. À repérer avant de coder :

- le nombre de forums varie selon les jours (1 seul forum les 3 et 4 janvier, 7 les 6 et 7, 2 le 10) ;
- `stopbullying` est peu actif (72 posts) et `weedDetox` disparaît après le 7 janvier ;
- `forum` et `date_extraction` ne sont pas dans les fichiers : elles se déduisent du nom du fichier et du dossier.

## Partie 1 – Spécifier avant de coder (20 min)

Dossier : `partie1-2_etl/`.

1. **Explorer.** Ouvrez deux extractions successives (2026-01-05 et 2026-01-06). Combien de fichiers, de lignes,
   de colonnes ? Combien d'`id_post` du 5 se retrouvent le 6 ? Qu'en déduisez-vous pour le chargement ?
2. **Spécifier.** Complétez `spec_etl_a_completer.md` : paramètres de `etl()`, règles de transformation, règle de
   fusion avec l'existant, événements journalisés et leur niveau, liste des fonctions.
3. **Prédire le jeu de test.** `data_test/` contient 4 petits fichiers répartis sur 3 dates. Sans rien exécuter,
   écrivez dans `test_etl.py` (`NB_ATTENDU`) le nombre de posts uniques attendu après les 3 chargements.
4. **Repérer les pièges.** Certains fichiers de test ne se comportent pas comme les données réelles. Lesquels, et
   que doit faire votre ETL : corriger, ignorer en WARN, ou s'arrêter en ERROR ? Inscrivez la règle dans la spécification.

## Partie 2 – Développer l'ETL incrémental (50 min)

Fichiers à compléter : `log_functions.py`, `etl_functions.py`, `etl_pipeline.py`. Tout se lance par `python test_etl.py`.

1. **Logs (5 min).** Complétez `get_logger()` avec le module `logging` : un `FileHandler` et un `StreamHandler`,
   même format. Ligne attendue : `[2026-12-10 14:42:07] [INFO] Début de l'ETL pour 2026-01-06`.
2. **Extraction (15 min).** Dans `extract_data()` : dossier absent → exception (journalisée en ERROR par `etl()`) ;
   `Path.glob("*.csv")` ; chaque lecture dans un `try / except` (fichier illisible ou incomplet = WARN) ;
   colonnes `forum` (via `Path.stem`) et `date_extraction` ; `pd.concat()`. Renvoyez aussi les lignes lues par forum.
3. **Transformation (10 min).** Dans `transform_data()` : noms de colonnes en minuscules, `date_heure_post` en
   date-heure, suppression des lignes sans `id_post` ou sans date, compteurs en entiers (`Int64`), dédoublonnage
   sur `id_post` en gardant l'extraction la plus récente.
4. **Chargement (10 min).** Dans `load_data()` : fusion avec `output/posts_reddit.csv`, dédoublonnage, réécriture,
   nombre de posts nouveaux par forum. Quelle ligne gardez-vous quand un post existe déjà ? Puis branchez tout dans `etl()`.
5. **Tester (10 min).** `python test_etl.py` : le jeu de test, les vraies données, puis la relance d'une même date
   qui doit ajouter 0 ligne.

**Valeurs de contrôle** – chargement des dates dans l'ordre :

| Date d'extraction | Fichiers lus | Lignes lues | Nouvelles lignes | Total cumulé |
|---|---|---|---|---|
| 2026-01-03 | 1 | 188 | 188 | 188 |
| 2026-01-04 | 1 | 188 | 0 | 188 |
| 2026-01-05 | 5 | 3 261 | 3 073 | 3 261 |
| 2026-01-06 | 7 | 5 261 | 2 274 | 5 535 |
| 2026-01-07 | 7 | 5 262 | 607 | 6 142 |
| 2026-01-08 | 6 | 5 072 | 539 | 6 681 |
| 2026-01-09 | 6 | 5 073 | 568 | 7 249 |
| 2026-01-10 | 2 | 2 000 | 33 | 7 282 |

**Pièges classiques** : lisez toujours `id_post` en texte (`dtype={"id_post": str}`), à la lecture des sources comme
à la relecture de `posts_reddit.csv` ; n'ajoutez les handlers `logging` qu'une fois, sinon chaque ligne de log
s'écrit en double.

## Partie 3 – Tracer les exécutions (35 min)

1. **Une ligne par exécution.** Encapsulez le corps de `etl()` dans `try / except / finally`. Créez un
   `id_execution` horodaté à la milliseconde. Dans le `finally`, ajoutez une ligne à `output/chargement.csv`
   (`to_csv(mode="a", header=not fichier.exists())`) : `id_execution`, `date_extraction`, `date_debut`, `date_fin`,
   `duree_secondes`, `statut` (`succès` / `erreur`), `message_erreur`, `nb_lignes_lues`, `nb_lignes_transformees`,
   `nb_lignes_chargees`.
2. **Une ligne par forum** dans `output/historique_chargement.csv` : `id_execution`, `date_extraction`, `forum`,
   `nb_lignes_lues`, `nb_lignes_chargees`. On ajoute, on n'écrase jamais.
3. **Provoquer une erreur** : `etl("2026-01-11")` ne doit pas planter, mais laisser une ligne `erreur` dans
   `chargement.csv` et une ligne `[ERROR]` dans le log.
4. **Rapport (bonus).** Complétez `partie3_suivi/rapport_etl.py`, puis :
   `python rapport_etl.py --date-extraction 2026-01-10`.

**Contrôle** : pour l'exécution du 2026-01-06, 0 ligne chargée pour `stopbullying` et `weedDetox`, 1 000 pour
`mentalhealth` et `zoloft`.

## Partie 4 – Historiser les posts en SCD type 2 (35 min)

Dossier : `partie4_historisation/`. Votre pipeline écrase l'ancienne valeur d'un post (type 1) ; on veut
savoir combien de commentaires avait un post à n'importe quelle date.

1. Chaque post porte `version`, `date_debut_validite`, `date_fin_validite` (vide = en cours) et `is_current`.
2. Complétez `historisation.py` : `has_changed()` (deux valeurs manquantes sont égales), `create_new_version()`,
   `close_version()`, `get_current_version()`, `historiser_batch()`, `etat_a_date()`.
3. Règles : post inconnu → version 1 ; inchangé → rien ; modifié → on ferme la version courante et on crée la
   suivante. Un post absent d'une extraction n'est pas fermé : il peut réapparaître.
4. `python historisation.py` sur `data_test/` (3 dates, 5 posts). **Attendu** : 10 versions, 5 en cours ;
   `post_3` version 2 valide du 2020-01-02 au 2020-01-03 ; `post_4` garde une seule version.
5. Combien de réactions avait `post_3` le 2020-01-02 ?

Question de réflexion : sur les vraies données, aucun post ne change entre deux extractions. Que vaut un SCD2 ici ?

## Partie 5 – Modéliser (15 min)

Dossier : `partie5_modelisation/`. Un cas par binôme (cas = numéro du binôme modulo 3, plus 1), les plus
rapides font les trois. Chaque script lit ses données dans `data/`, dit ce qu'il reste à compléter et
vérifie le résultat. Correction collective en fin de séance.

1. **Alimenter une dimension** (`cas1_dimension.py`) : insérer les nouveaux médicaments du flux sans doublon et
   sans modifier les identifiants existants. Quel identifiant reçoivent Med E et Med F ?
2. **Aligner des codes** (`cas2_transcodage.py`) : compléter `data/transcodage_a_completer.csv`, puis relier les
   codes d'actes locaux au référentiel. Le flux du lendemain contient un code inconnu : il ne doit pas faire
   planter l'ETL (chargé avec `id_ref = 0` et signalé en WARN).
3. **Calculer une feature** (`cas3_feature.py`) : réhospitalisation à 30 jours, une valeur par séjour
   (`groupby` + `shift`). Dans quelle couche de l'architecture du cours range-t-on cette variable ?

## Rendu

Dossier zippé ou dépôt Git en fin de séance, **sans le dossier `data/`**. Si vous partez de
**Use this template**, créez votre dépôt en **Private** et ajoutez l'enseignant en collaborateur.

- [ ] `spec_etl_a_completer.md` rempli
- [ ] les fichiers Python des parties 1 à 3, qui s'exécutent sans erreur
- [ ] `output/chargement.csv`, `output/historique_chargement.csv` et `log/etl.log` (8 dates + une exécution en erreur)
- [ ] le rapport HTML, s'il est terminé
- [ ] `historisation.py` et `output/posts_historises.csv`
- [ ] le script de votre cas de la partie 5, qui s'exécute sans erreur

| Critère | Poids |
|---|---|
| Spécification cohérente avec le jeu de test | 15 % |
| ETL incrémental correct et idempotent | 35 % |
| Traçabilité : logs, suivi, erreur capturée | 25 % |
| Historisation SCD type 2 | 15 % |
| Lisibilité du code | 10 % |

## Ressources

- Robert C. Martin, *Coder proprement* (Clean Code), chapitre 3 « Fonctions »
- [pandas : lire et écrire des CSV](https://pandas.pydata.org/docs/user_guide/io.html#csv-text-files)
- [Module logging](https://docs.python.org/fr/3/howto/logging.html)

Exercices adaptés des TP d'Antoine Lamer (Master Data Science en santé, Université de Lille).
