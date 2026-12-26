# Reproduction et dépannage

[Retour au démarrage sous Windows](../README.md#démarrage-sous-windows) · [Tests et métriques](../README.md#tests-et-évaluation-du-gru) · [Protocole Phoenix](evaluation_agent.md)

## Choisir le bon parcours

| Situation | Étape suivante |
| --- | --- |
| Première installation avec PostgreSQL portable | Suivre le [README](../README.md#première-installation). La commande `scripts.rebuild` enchaîne les étapes ci-dessous. |
| Modèle et données déjà présents | Exécuter `.\lancer_application.bat --check` puis `.\lancer_application.bat`. |
| Étude du fonctionnement ou préparation interrompue | Lire les étapes ci-dessous. Identifier la dernière étape réussie et reprendre à la suivante, en conservant ensemble les sorties d’une même exécution. |
| Serveur PostgreSQL local déjà installé et à utiliser explicitement | Installer les dépendances du README, puis suivre la [configuration externe](#postgresql-existant) et la procédure manuelle. |

Utiliser PowerShell dans le dossier qui contient `app`, `src` et `README.md`. Dans VS Code, ouvrir cette racine et choisir `.venv\Scripts\python.exe` comme interpréteur.

## Préparation manuelle

Cette procédure détaille les modules de [scripts/rebuild.py](../scripts/rebuild.py). **Choisir soit la reconstruction automatique, soit ces étapes.** Les étapes de calcul réécrivent les sorties correspondantes, notamment les rapports et graphiques dans `reports`. Pour conserver une démonstration prête, travailler sur un clone neuf.

### 1. Préparer les données

```powershell
.\.venv\Scripts\python.exe -m src.data.pipeline
Import-Csv .\data\raw\history.csv | Where-Object customer_id -eq 'C00001' | Format-Table month_end,internet_gb,call_minutes,payment_delay_days,outstanding_mad
```

Avec la graine 42, le simulateur produit 30 000 observations dans `data/raw/history.csv` et 5 000 cibles dans `data/raw/targets.csv`. Les clients sont séparés avant l’ajustement des transformations.

| Archive dans `data/processed` | Forme de `X` | Utilisation |
| --- | --- | --- |
| `train.npz` | (3500, 6, 12) | Ajustement du prétraitement et entraînement |
| `validation.npz` | (750, 6, 12) | Choix du réseau et du seuil |
| `test.npz` | (750, 6, 12) | Évaluation finale |

Chaque archive contient les séquences `X`, les cibles `y` et les identifiants `customer_ids` dans le même ordre. `metadata.json` décrit les dates et les variables. `preprocessor.joblib` conserve les transformations ajustées sur l’entraînement. Charger uniquement les sauvegardes produites localement.

Le [rapport d’analyse](../reports/analyse_entrainement.md) décrit les 629 départs parmi les 3 500 clients d’entraînement et l’évolution des usages.

### 2. Entraîner le GRU sur processeur

```powershell
.\.venv\Scripts\python.exe -m src.models.train --smoke
.\.venv\Scripts\python.exe -m src.models.train
```

Le premier essai vérifie les dimensions sur 64 clients puis abandonne ses poids. L’entraînement complet compare deux tailles de réseau sur la validation. Il conserve les poids, la configuration, les transformations et l’ordre des variables dans `models/gru`. Voir la [sélection du modèle](../reports/selection_gru.json).

### 3. Calculer les prédictions et les métriques

```powershell
.\.venv\Scripts\python.exe -m src.models.predict
Get-Content -LiteralPath .\data\processed\test_scores.csv -TotalCount 6
Get-FileHash -LiteralPath .\data\processed\test_scores.csv -Algorithm SHA256
.\.venv\Scripts\python.exe -m src.evaluation.evaluate
```

La prédiction utilise les séquences de test sans lire les cibles. L’évaluation associe les scores aux cibles par identifiant et produit `data/processed/test_comparison.csv`, les [métriques](../reports/metrics_gru.json) et les courbes [d’apprentissage](../reports/figures/entrainement_gru.png) et [de test](../reports/figures/evaluation_gru.png). Pour recalculer uniquement les métriques à partir des scores déjà produits, utiliser la dernière commande.

### 4. Produire les explications SHAP

```powershell
.\.venv\Scripts\python.exe -m src.explainability.explain
```

La référence utilise 32 séquences de `train.npz`. La commande produit le [graphique des contributions](../reports/figures/contributions_shap.png) et `data/processed/shap_explanations.json`. Pour examiner un cas manqué par le modèle, comparer le score de C00008 à sa cible de juillet en deux lectures distinctes.

```powershell
.\.venv\Scripts\python.exe -m src.models.predict --customer-id C00008
Import-Csv .\data\raw\targets.csv | Where-Object customer_id -eq 'C00008'
```

### 5. Vérifier la livraison et ouvrir le site

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_delivery
.\lancer_application.bat --check
.\lancer_application.bat
```

Le premier appel au [backend](../src/backend.py) prépare le schéma et importe les historiques si la table des clients est vide. La vérification relit les 750 scores du test, les trois ensembles et les quatre dossiers de démonstration. Elle compare les résultats aux rapports présents. L’option `--output .\reports\verification.json` actualise le rapport de vérification si une nouvelle version est à documenter.

La page **Performances IA** utilise les trois archives NPZ, `test_scores.csv`, les rapports JSON et le CSV d’entraînement. Les supports de soutenance correspondent au modèle `gru-4a6bc299e2a3`. Un nouvel entraînement ne met pas à jour les captures ni les présentations.

## Configuration locale

### PostgreSQL portable

Sans fichier `.env`, le premier appel au backend génère les paramètres de connexion privés sur `127.0.0.1` et installe les fichiers de la base dans `.local/pgdata`. Le paquet `pgembed` fournit les exécutables. Conserver le fichier `.env` associé à cette base. Les journaux du serveur se trouvent dans `.local/postgres.log`.

Après avoir arrêté Streamlit, cette commande permet d’arrêter uniquement le serveur portable. Le projet le redémarre au prochain accès.

```powershell
.\.venv\Scripts\python.exe -m src.database.local
```

### PostgreSQL existant

Cette option concerne un serveur local déjà démarré. Préparer une base dédiée et un rôle autorisé à créer le [schéma et les tables](../src/database/schema.sql). Dans un clone neuf, après installation de `requirements.txt`, créer le fichier privé à partir de [.env.example](../.env.example).

```powershell
if (-not (Test-Path -LiteralPath .\.env)) {
    Copy-Item -LiteralPath .\.env.example -Destination .\.env
}
```

Renseigner les champs suivants dans `.env` avec un éditeur local. Ne jamais publier ce fichier.

| Variable | Valeur ou rôle |
| --- | --- |
| `TELECOM_PG_MODE` | `external` pour un serveur local existant, `portable` pour la base gérée automatiquement |
| `PGHOST` | `127.0.0.1` ou `localhost` |
| `PGPORT` | Port du serveur, par exemple `5432` |
| `PGDATABASE` | Nom de la base dédiée |
| `PGUSER` et `PGPASSWORD` | Identifiant et mot de passe du rôle PostgreSQL |

Suivre ensuite les [étapes manuelles](#préparation-manuelle). Le garde-fou de `scripts.rebuild` refuse tout fichier `.env` existant, y compris celui du mode externe. Le projet laisse la gestion de ce serveur à son propriétaire.

### Phoenix

Le [lanceur](../scripts/phoenix_server.py) impose `PHOENIX_HOST=127.0.0.1`, `PHOENIX_PORT=6006` et `PHOENIX_GRPC_PORT=4317`. Il définit `PHOENIX_WORKING_DIR` dans `.local/phoenix` et désactive la télémétrie et les ressources externes. Aucun réglage Phoenix n’est à ajouter dans `.env`. Les résultats locaux et les références de la dernière comparaison restent dans `.local/benchmark`.

## Contrôles complémentaires

Depuis la racine, tester une recommandation en aperçu et vérifier les fichiers destinés au dépôt. Le dernier contrôle nécessite un clone Git.

```powershell
.\.venv\Scripts\python.exe -c "from src.backend import open_backend; api = open_backend(); print(api.dashboard()['customers']); print(api.recommend('C01650')['justification'])"
.\.venv\Scripts\python.exe -m scripts.check_release
```

La recherche de motifs sensibles complète la revue manuelle. Le [contrôle de publication](../scripts/check_release.py) vérifie aussi les liens locaux et les captures du README.

## Dépannage

| Symptôme | Vérification |
| --- | --- |
| `.\.venv\Scripts\python.exe` introuvable | Lancer `Get-Location` et `Test-Path .\README.md`. Si le terminal affiche `C:\Windows\System32`, ouvrir le dossier du dépôt dans VS Code puis un nouveau terminal. Vérifier ensuite `Test-Path .\.venv\Scripts\python.exe`. |
| `scripts.rebuild` signale qu’un fichier existe déjà | Vérifier les prérequis avec `.\lancer_application.bat --check`. Reprendre la première étape manquante si l’installation est incomplète. Conserver les données et le fichier de connexion. |
| `PostgreSQL inaccessible` | En mode portable, vérifier la présence du fichier `.env` d’origine et lire `.local/postgres.log`. En mode externe, vérifier le service, le port et les droits du rôle. |
| Port 8501 occupé | Consulter [l’application locale](http://127.0.0.1:8501). Pour lancer Streamlit sur un autre port, utiliser `.\.venv\Scripts\python.exe -m streamlit run .\app\main.py --server.port=8502` puis ouvrir [le port 8502](http://127.0.0.1:8502). |
| Phoenix est déjà ouvert ou erreur Windows 10048 | Réutiliser [Phoenix](http://127.0.0.1:6006). Vérifier les ports 6006 et 4317 si l’interface reste inaccessible. |
| `last.json` absent pendant `verify` | Démarrer Phoenix et exécuter `.\.venv\Scripts\python.exe -m scripts.evaluate_agent compare` une première fois sur ce poste. |

## Organisation du dépôt

| Chemin | Rôle |
| --- | --- |
| `src/data`, `data/raw`, `data/processed` | Génération, contrôles et préparation des séquences |
| `src/models`, `src/evaluation`, `src/explainability` | GRU, métriques et explications SHAP |
| `src/database`, `src/business`, `src/agent` | PostgreSQL, règles et graphe LangGraph |
| `src/benchmark`, `scripts/evaluate_agent.py` | Cas, traces et notation dans Phoenix |
| `app`, `config` | Application Streamlit et catalogue |
| `tests`, `scripts` | Tests, reconstruction et contrôles de livraison |
| `docs`, `reports`, `output` | Documentation, résultats et supports de soutenance |

Les fichiers privés, les poids dans `models/gru` et les données générées restent hors Git. La [présentation initiale](../output/presentation/Soutenance_Projet_4.pptx) et la [présentation avec Phoenix](../output/presentation/Soutenance_Phoenix.pptx) sont disponibles séparément.
