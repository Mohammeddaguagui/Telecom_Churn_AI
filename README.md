# Prédiction de la résiliation et fidélisation dans les télécoms

Projet 4 de Mohammed Daguagui et Saad Essayafi.

[Présentation de soutenance](output/presentation/Soutenance_Phoenix.pptx) · [Installation Windows](#démarrage-sous-windows) · [Démonstration Phoenix](docs/evaluation_agent.md)

L'objectif est d'estimer le risque de résiliation du mois suivant à partir de six mois
d'historique. Un agent explique ensuite le score et recommande une action
autorisée par les règles commerciales.

Le GRU est entraîné et évalué sur des données synthétiques.
Dans les 10 % de scores les plus élevés, il retrouve 35 des 149 départs du test.
Le [rapport d'évaluation](reports/evaluation_gru.md) détaille les résultats et les erreurs.
Les [explications SHAP](reports/explications_shap.md) montrent quels facteurs ont
fait varier le score de quatre clients.
Le [journal d'avancement](docs/avancement.md) retrace les vérifications.
Le [backend Python](src/backend.py) relie PostgreSQL, le GRU, SHAP, les offres et
LangGraph. Le [guide d'intégration](docs/backend.md) décrit les appels de l'application web.

**Évaluation de l’agent dans Phoenix.** Sur [12 dossiers ciblés](docs/evaluation_agent.md),
le graphe complet prend 12 décisions conformes à la référence contre 10 pour la
configuration sans diagnostic. Aucune version ne propose d’offre interdite.
Le [bilan détaillé](reports/agent_phoenix.json) contient les sorties, durées et
commentaires pour les 24 exécutions. Ces cas mesurent le respect du catalogue.

![Tableau de bord des clients synthétiques](reports/captures/tableau-de-bord.png)

![Diagnostic proposé et remise refusée pour C01650](reports/captures/decision-C01650.png)

## Dossier de soutenance

| Support | Contenu |
| --- | --- |
| [Rapport PDF](output/pdf/Rapport_Telecom_Retention_AI.pdf) | Protocole, résultats, cas clients et limites |
| [Présentation avec Phoenix](output/presentation/Soutenance_Phoenix.pptx) | 18 diapositives avec notes, architecture, comparaison A/B et captures |
| [Protocole et répétition en direct](docs/evaluation_agent.md) | Les 12 cas, quatre critères, mesures et navigation dans Phoenix |
| [Présentation initiale](output/presentation/Soutenance_Projet_4.pptx) | Version du 16 décembre, 11 diapositives |
| [Fiche à imprimer](output/pdf/Fiche_de_soutenance.pdf) | Aide-mémoire de la démonstration et questions du jury |
| [Déroulé de la démonstration et 20 questions](docs/soutenance.md) | Parcours admissible et refusé, réponses courtes |
| [Architecture et agent](docs/diagrammes.md) | Deux diagrammes Mermaid et leurs rendus PNG |
| [Galerie des captures](reports/captures/README.md) | Six écrans et détail des décisions dans une session isolée |
| [Résultats vérifiés](reports/verification.json) | 750 scores contrôlés, métriques et quatre dossiers rejoués |

Le test réservé donne une ROC-AUC de 0,7182 et une PR-AUC de 0,3947 par précision
moyenne non interpolée. Le Recall@10% vaut 23,49 %. Ces résultats portent sur le
classement des départs simulés. Aucune offre n'a été envoyée et le nombre de départs
évités reste inconnu.

## Ouvrir Telecom Retention AI

Sur le poste préparé, double-cliquer sur **[lancer_application.bat](lancer_application.bat)**.
Le navigateur ouvre [l'application locale](http://127.0.0.1:8501). Garder la fenêtre de
lancement ouverte. Pour arrêter le site, utiliser Ctrl+C dans cette fenêtre.
PostgreSQL et le modèle sauvegardé sont chargés à la première consultation.

Dans **Portefeuille clients**, rechercher `C00207`, choisir **Analyser ce client** puis
**Obtenir une stratégie de rétention**. Seul le lancement explicite de l'agent
enregistre la demande. Aucune offre n'est envoyée. Le [guide de l'interface](docs/phase6.md)
précise les seuils, les limites et les contrôles disponibles.

Pour un lancement manuel depuis le terminal PowerShell de VS Code, si le serveur est arrêté, exécuter

```powershell
.\.venv\Scripts\python.exe -m streamlit run .\app\main.py --server.port=8501
```

Ouvrir ensuite l'adresse locale ci-dessus. Sur une nouvelle machine, installer les
dépendances et restaurer les données et les poids ou suivre les étapes de préparation
ci-dessous. Le démarrage du site ne lance aucun entraînement.

## Démarrage sous Windows

La configuration a été vérifiée avec Python 3.13.4 64 bits et Git pour Windows.
Pour une nouvelle installation, ouvrir PowerShell dans le dossier où créer la
copie du projet et exécuter les commandes suivantes.

```powershell
git clone https://github.com/Mohammeddaguagui/Telecom_Churn_AI.git
Set-Location -LiteralPath .\Telecom_Churn_AI
```

Si le dépôt est déjà cloné, ouvrir son dossier dans VS Code et utiliser un
terminal PowerShell à sa racine.

À la première installation sur une autre machine, créer l'environnement s'il est absent
et installer les dépendances du projet.

```powershell
if (-not (Test-Path .\.venv)) { py -3.13 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r .\requirements.txt
```

Dans VS Code, sélectionner `.venv\Scripts\python.exe` comme interpréteur Python.
Les commandes ci-dessous utilisent directement cet exécutable. Aucune activation
ni modification de la stratégie PowerShell n'est nécessaire.

**Premier démarrage depuis Git**. Utiliser Python 3.13 x64 sous Windows et prévoir un accès à PyPI et à
l'index CPU de PyTorch pour l'installation. Aucun serveur de base de données
externe ni GPU n'est nécessaire. Ne pas copier `.env.example` en mode portable.
Après l'installation ci-dessus, exécuter une seule fois dans un clone neuf

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m scripts.rebuild
.\lancer_application.bat
```

Le script refuse de remplacer une démo existante. Il régénère aussi les rapports
de calcul dans cette copie. En cas d'interruption, reprendre manuellement à l'étape
manquante. Voici les commandes équivalentes, à utiliser uniquement pour une
reconstruction séparée.

```powershell
.\.venv\Scripts\python.exe -m src.data.pipeline
.\.venv\Scripts\python.exe -m src.models.train --smoke
.\.venv\Scripts\python.exe -m src.models.train
.\.venv\Scripts\python.exe -m src.models.predict
.\.venv\Scripts\python.exe -m src.evaluation.evaluate
.\.venv\Scripts\python.exe -m src.explainability.explain
.\.venv\Scripts\python.exe -m scripts.verify_delivery
.\lancer_application.bat --check
.\lancer_application.bat
```

Le contrôle `verify_delivery` initialise PostgreSQL via pgembed et importe les
historiques si la table est vide. Il demande quatre aperçus. La référence de SHAP
est tirée de 32 séquences dans `train.npz`. Le prétraitement sauvegardé dans
`data/processed` doit correspondre à celui du modèle. La page des performances
utilise les trois jeux NPZ, `test_scores.csv`, les rapports JSON et l'historique
CSV de l'entraînement. Conserver ensemble les fichiers d'une même exécution.
Ne charger que des fichiers joblib produits localement.

Les fichiers PDF, le PowerPoint initial et les captures Streamlit décrivent la version
`gru-4a6bc299e2a3` du 16 décembre. Un nouvel entraînement ne modifie pas ces
supports. Comparer la version et les résultats avant de les présenter.

## Générer et préparer les données

Depuis la racine du projet, lancer le traitement complet de la phase 2.
Une nouvelle exécution régénère les mêmes fichiers locaux avec la graine 42.

```powershell
.\.venv\Scripts\python.exe -m src.data.pipeline
Import-Csv .\data\raw\history.csv | Where-Object customer_id -eq 'C00001' | Format-Table month_end,internet_gb,call_minutes,payment_delay_days,outstanding_mad
```

Le traitement crée 30 000 relevés dans `data/raw/history.csv` et 5 000 cibles
dans `data/raw/targets.csv`. Il sépare les clients avant d'ajuster le prétraitement.

| Fichier dans `data/processed` | Forme de `X` | Utilisation |
| --- | --- | --- |
| `train.npz` | (3500, 6, 12) | Analyse et entraînement |
| `validation.npz` | (750, 6, 12) | Choix des paramètres et du seuil |
| `test.npz` | (750, 6, 12) | Évaluation finale réservée |

Chaque fichier contient les séquences `X`, les cibles `y` et les identifiants
`customer_ids` dans le même ordre. `metadata.json` décrit les dates et les variables.
`preprocessor.joblib` conserve les transformations ajustées sur l'entraînement.
Charger uniquement la sauvegarde produite localement.

Dans l'entraînement, 629 clients sur 3 500 résilient en juillet (17,97 %).
Le [rapport d'analyse](reports/analyse_entrainement.md) montre l'évolution des usages
et les six relevés d'un client fictif. Consulter les [hypothèses de simulation](docs/simulation.md)
et le [contrat d'intégration](docs/contrat.md) avant de réutiliser les champs.

## Entraîner et évaluer le GRU

PyTorch CPU est inclus dans `requirements.txt`. Après la préparation des données,
ces commandes reproduisent l'expérience sur le processeur. Elles remplacent les
sorties locales de la phase 3. Pour consulter un score existant, passer directement
à la section suivante.

```powershell
.\.venv\Scripts\python.exe -m src.models.train --smoke
.\.venv\Scripts\python.exe -m src.models.train
.\.venv\Scripts\python.exe -m src.models.predict
Get-Content -LiteralPath .\data\processed\test_scores.csv -TotalCount 6
Get-FileHash -LiteralPath .\data\processed\test_scores.csv -Algorithm SHA256
.\.venv\Scripts\python.exe -m src.evaluation.evaluate
```

1. Le contrôle court entraîne un GRU sur 64 clients puis abandonne ses poids.
2. L'entraînement complet reprend ce contrôle, compare deux tailles de réseau
   sur validation et sauvegarde le modèle choisi dans `models/gru`, avec sa
   configuration, ses transformations et l'ordre des variables.
3. La prédiction génère les scores des 750 clients réservés à partir de `X`.
   Les identifiants permettent d'associer chaque score au bon client.
4. L'évaluation compare ces scores à `y`, produit `data/processed/test_comparison.csv`,
   [les métriques](reports/metrics_gru.json) et les courbes de
   [validation](reports/figures/entrainement_gru.png) et de [test](reports/figures/evaluation_gru.png).
   Les scores et les cibles du test ne servent à aucun réglage.

## Vérifier une prédiction sans réentraîner

La première commande utilise le modèle sauvegardé et les six relevés du client
dans `history.csv`. La seconde lit séparément sa cible de juillet. Cet exemple
montre un départ que le modèle a manqué.

```powershell
.\.venv\Scripts\python.exe -m src.models.predict --customer-id C00008
Import-Csv .\data\raw\targets.csv | Where-Object customer_id -eq 'C00008'
```

## Expliquer les scores avec SHAP

Après l'entraînement, la première commande explique un seul client à partir de ses
six relevés, sans réentraînement. La deuxième reproduit les quatre exemples du
rapport, dont deux erreurs de prédiction.

```powershell
.\.venv\Scripts\python.exe -m src.explainability.explain --customer-id C01650
.\.venv\Scripts\python.exe -m src.explainability.explain
```

Le terminal affiche la référence, le score, les trois principales contributions
signées, la somme des autres variables et l'écart de reconstruction. L'exécution
sans identifiant produit le [graphique des contributions](reports/figures/contributions_shap.png)
et le détail local dans `data/processed/shap_explanations.json`.
Les contributions décrivent les variations du score du modèle. Elles ne permettent
pas d'établir pourquoi un client a résilié.

## Utiliser le backend de la phase 5

Le premier appel à `open_backend()` prépare la base locale et charge les ressources
du modèle. Les commandes PowerShell servent au développement et aux tests.
L'interface appelle ces mêmes fonctions directement en Python.

Après les phases 2 et 3, essayer un aperçu sans ajouter de ligne au journal.

```powershell
.\.venv\Scripts\python.exe -c "from src.backend import open_backend; api = open_backend(); print(api.dashboard()['customers']); print(api.recommend('C01650')['justification'])"
```

L'instance PostgreSQL du projet démarre sur la boucle locale Windows.
Le dossier `.local/pgdata` et le fichier `.env` généré doivent être conservés ensemble
et rester privés. La [configuration des offres](config/offers.json) est versionnée.
Les recommandations ne contactent aucun client et n'appliquent aucune remise.

## Évaluer les deux versions avec Phoenix en local

Le serveur d’observation est facultatif pour Streamlit. Une fois les données
et le GRU reconstruits, ouvrir un autre terminal à la racine. Installer le
serveur séparément à la première utilisation, puis le lancer.

```powershell
py -3.13 -m venv .venv-phoenix
.\.venv-phoenix\Scripts\python.exe -m pip install --prefer-binary --no-compile -r requirements-phoenix.txt
.\.venv-phoenix\Scripts\python.exe -m pip check
.\.venv-phoenix\Scripts\python.exe -m scripts.phoenix_server
```

Attendre [Phoenix](http://127.0.0.1:6006). Dans le terminal du projet,
utiliser l’environnement principal pour la démo de C01650, la comparaison
et la relecture des traces. Le programme ne fournit aucun identifiant de
demande à l’agent. Tous ces appels restent en aperçu.

```powershell
.\.venv\Scripts\python.exe -m scripts.evaluate_agent demo
.\.venv\Scripts\python.exe -m scripts.evaluate_agent compare
.\.venv\Scripts\python.exe -m scripts.evaluate_agent verify
```

Ouvrir **Tracing** puis **Telecom-Retention** pour la démo. Dans **Datasets
& Experiments**, ouvrir le jeu **Rétention**, sélectionner les deux expériences
de même horodatage et comparer A et B. A conserve la remise, B donne aussi
priorité au diagnostic dès deux incidents en juin. Le [guide de lecture](docs/evaluation_agent.md)
explique les sorties anticipées et la différence entre conformité et priorité.
Après Ctrl+C et redémarrage du serveur, la commande `verify` contrôle la
persistance sans relancer les calculs.

![Comparaison des deux agents, quatre critères et détail des réponses](reports/captures/phoenix-comparaison.png)

![Trace du refus de remise à C01650](reports/captures/phoenix-trace.png)

### Configuration locale

| Paramètre | Rôle |
| --- | --- |
| `TELECOM_PG_MODE` | Sans fichier `.env`, le premier appel génère le mode `portable`. Le mode `external` utilise une instance locale existante. |
| `PGHOST`, `PGPORT` | Adresse de boucle locale et port. Le mode portable choisit un port libre. |
| `PGDATABASE`, `PGUSER`, `PGPASSWORD` | Base, utilisateur et mot de passe PostgreSQL. Valeurs privées dans `.env`. |
| `PHOENIX_HOST`, `PHOENIX_PORT`, `PHOENIX_GRPC_PORT` | Le lanceur impose `127.0.0.1`, HTTP 6006 et gRPC 4317. |
| `PHOENIX_WORKING_DIR` | Le lanceur utilise `.local/phoenix` pour SQLite. |
| `PHOENIX_TELEMETRY_ENABLED`, `PHOENIX_ALLOW_EXTERNAL_RESOURCES` | Le lanceur fixe les deux paramètres à `false`. |

Les appels d’évaluation utilisent la bibliothèque standard de Python et
l’API REST du serveur 23.2.0. Aucune clé API à fournir. Voir la
[configuration de Phoenix](https://arize.com/docs/phoenix/self-hosting/configuration)
et le [guide des expériences](https://arize.com/docs/phoenix/get-started/get-started-experiments).

## Vérifications

```powershell
.\.venv\Scripts\python.exe -m pip --version
.\.venv\Scripts\python.exe -m pip check
.\lancer_application.bat --check
.\.venv\Scripts\python.exe -m pytest -q -W error
.\.venv\Scripts\python.exe -m scripts.verify_delivery
.\.venv\Scripts\python.exe -m scripts.check_release
```

La commande `scripts.verify_delivery` refait les prédictions à partir des données brutes, vérifie
les trois ensembles et compare les résultats au rapport archivé. Les quatre appels
à l'agent restent en mode aperçu. Ajouter `--output reports/verification.json` pour
actualiser la copie des mesures après une nouvelle expérience.

Les tests contrôlent l'environnement, la séparation des clients, les séquences, le GRU
et les métriques, SHAP, les règles commerciales et LangGraph. Les tests
de `tests/test_postgres.py` démarrent un vrai PostgreSQL temporaire séparé et nécessitent
le GRU sauvegardé. Le test `test_saved_gru_without_targets` nécessite les poids et les
scores locaux. Il reconstitue les entrées depuis les seuls historiques et reproduit
les scores dans un dossier temporaire. AppTest contrôle aussi les six pages et
l'enregistrement unique d'une décision après rafraîchissement.
Le paquet `scikit-learn` s'importe en Python sous le nom `sklearn`.

Les 30 tests de `tests/test_benchmark.py` utilisent le vrai graphe, des scores
contrôlés et un dépôt en mémoire ou vérifient les garde-fous des scripts. Les
expériences réelles restent une commande distincte. Dans un dépôt Git,
`scripts.check_release` vérifie les fichiers candidats et les liens du README.
Sa recherche de motifs sensibles complète la revue manuelle.

## Organisation du travail

| Dossiers | Rôle prévu |
| --- | --- |
| `data/raw`, `data/processed` | Historiques et cibles, puis séquences préparées |
| `src/data`, `notebooks`, `reports/figures` | Simulation, contrôles et analyse des données |
| `src/models`, `src/evaluation`, `src/explainability` | Entraînement du GRU, mesure des performances et explications SHAP |
| `models` | Poids et transformations sauvegardés localement |
| `src/database`, `src/business`, `src/agent` | Accès à PostgreSQL, règles d'éligibilité et orchestration avec LangGraph |
| `src/benchmark`, `scripts/evaluate_agent.py` | Cas de référence, traces, notation et vérification dans Phoenix |
| `app`, `config` | Interface Streamlit et configuration commune |
| `tests`, `docs` | Tests et documentation partagée |
| `scripts`, `output` | Contrôles de livraison et supports de soutenance |

Pour utiliser une instance PostgreSQL locale déjà disponible, consulter
[les options de connexion](docs/backend.md) et le modèle `.env.example`.
Git ignore les secrets locaux, la base, l'environnement, les caches, les données
générées et les poids.
