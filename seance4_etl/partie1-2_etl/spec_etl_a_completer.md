# Spécifications du pipeline ETL – Forums Reddit santé

Binôme : ............................................

## 0. Paramètres de la fonction `etl()`
| Paramètre | Rôle | Valeur par défaut |
|---|---|---|
| `date_extraction` | | |
| `path_input` | | |
| `path_output` | | |
| `log_path` | | |

## 1. Extraction
- Fichiers lus : 
- Colonnes ajoutées (et d'où viennent-elles) : 
- Anomalies à détecter (et niveau de log associé) : 

## 2. Transformation
| Règle | Pourquoi | Fonction pandas envisagée |
|---|---|---|
| Harmonisation des noms de colonnes | | |
| Typage des dates et des compteurs | | |
| Lignes rejetées | | |
| Dé-duplication intra-extraction | | |

## 3. Chargement (logique incrémentale)
- Fichier cible : 
- Règle de fusion avec l'existant : 
- Quelle version garder quand un `id_post` existe déjà ? Pourquoi ? 
- Que doit-il se passer si on relance deux fois la même date ? 

## 4. Logs
| Événement | Niveau | Message type |
|---|---|---|
| Début / fin de l'ETL | INFO | |
| Dossier d'extraction absent | | |
| Fichier illisible | | |
| Aucune ligne nouvelle pour un forum | | |

## 5. Jeu de test (`data_test/`)
- Cas couverts par chaque fichier : 
- Pièges repérés : 
- Résultat attendu après les 3 extractions (nombre de posts uniques, forums) : 

## 6. Fonctions
| Fonction | Entrée | Sortie | Fichier |
|---|---|---|---|
| `etl()` | | | `etl_pipeline.py` |
| `extract_data()`, `transform_data()`, `load_data()` | | | `etl_functions.py` |
| `get_logger()` | | | `log_functions.py` |
