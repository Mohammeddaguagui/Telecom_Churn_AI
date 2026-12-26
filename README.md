# Telecom Retention AI

**Projet 4 · Prédiction de la résiliation et stratégie de fidélisation**

Mohammed Daguagui et Saad Essayafi

[Installation](#démarrage-sous-windows) · [Démonstration](#démonstration-dans-streamlit) · [Tests et métriques](#tests-et-évaluation-du-gru) · [Expériences Phoenix](#évaluation-de-lagent-avec-phoenix) · [Rapport PDF](output/pdf/Rapport_Telecom_Retention_AI.pdf) · [Soutenance PowerPoint](output/presentation/Soutenance_Phoenix.pptx)

L’application aide un conseiller à répondre à deux questions. **Quels clients risquent de résilier le mois prochain ? Quelle action peut-on leur proposer ?**

Un GRU entraîné avec PyTorch lit six mois d’historique par client. SHAP explique les variables qui font varier le score. L’agent LangGraph vérifie ensuite les [règles commerciales](config/offers.json), recommande une action et peut en conserver la justification dans PostgreSQL. Le conseiller suit ce parcours dans Streamlit. Aucune offre n’est envoyée au client.

Le projet utilise **5 000 clients synthétiques** et **30 000 relevés** de janvier à juin 2026 pour prévoir les résiliations de juillet. Le modèle, la base et l’interface fonctionnent localement sur processeur.

## Démarrage sous Windows

**Prérequis** — Windows 64 bits, PowerShell, Git pour Windows et Python 3.13 x64 avec le lanceur `py`. La configuration de référence utilise Python 3.13.4. L’installation nécessite un accès à PyPI et au dépôt des paquets CPU de PyTorch. Le paquet `pgembed` fournit PostgreSQL. L’application fonctionne sans GPU et sans clé API.

### Première installation

Dans PowerShell, depuis le dossier qui accueillera le dépôt, vérifier les outils, télécharger le code et entrer dans le projet.

```powershell
git --version
py -3.13 --version
git clone https://github.com/Mohammeddaguagui/Telecom_Churn_AI.git
Set-Location -LiteralPath .\Telecom_Churn_AI
```

Si vous avez déjà téléchargé le code, ouvrez le dossier contenant `README.md` et `lancer_application.bat` dans VS Code. Toutes les commandes suivantes partent de ce dossier.

**Sur un clone neuf**, ne créez pas de fichier `.env`. Installez les [dépendances principales](requirements.txt), reconstruisez les fichiers locaux puis démarrez l’application.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r .\requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m scripts.rebuild
.\lancer_application.bat
```

- **Configuration standard** — Le projet choisit un port local libre, génère un mot de passe et crée `.env` et `.local/pgdata`. Conservez-les ensemble, hors Git. Le modèle [.env.example](.env.example) sert uniquement à [connecter une instance locale existante](docs/reproduction.md#postgresql-existant).
- **Préparation initiale** — Les données et poids générés sont exclus de Git. [scripts.rebuild](scripts/rebuild.py) simule les historiques, prépare les séquences, entraîne le GRU, évalue le modèle, calcule SHAP et vérifie quatre dossiers en aperçu. Il refuse d’écraser une installation existante.
- **Résultat attendu** — Le navigateur ouvre [Telecom Retention AI](http://127.0.0.1:8501). Le tableau de bord affiche 5 000 clients et 30 000 relevés. Les indicateurs PostgreSQL et Modèle GRU doivent être en ligne.

### Relancer une installation prête

Double-cliquez sur [lancer_application.bat](lancer_application.bat) ou exécutez cette commande à la racine du dépôt.

```powershell
.\lancer_application.bat
```

Le lanceur réutilise les poids sauvegardés. Gardez le terminal ouvert pendant la démonstration. Pour arrêter Streamlit, utilisez `Ctrl+C` dans ce terminal. Si la préparation a été interrompue, consultez le [guide de reprise étape par étape](docs/reproduction.md).

## Démonstration dans Streamlit

1. Ouvrez **Portefeuille clients**, recherchez `C01650` et choisissez **Analyser ce client**.
2. Dans **Analyse prédictive**, comparez la courbe Internet et les contributions SHAP. La consommation passe de 84,17 Go à 24,28 Go entre janvier et juin.
3. Cliquez sur **Obtenir une stratégie de rétention** pour consulter les conditions des deux offres. Ce premier aperçu laisse le journal inchangé.
4. Pour enregistrer une décision, choisissez **Lancer l’agent de rétention**, puis ouvrez **Historique des décisions**. Vérifiez le client, les règles, la justification et les versions du modèle et de la politique.

| Client | Score GRU de référence | Action recommandée | Motif déterminant |
| --- | ---: | --- | --- |
| `C01650` | 90,99 % | Diagnostic technique gratuit | Deux incidents en juin. Les 86,80 MAD d’impayé bloquent la remise. |
| `C02789` | 73,23 % | Remise de 10 % pendant trois mois | 74 mois d’ancienneté, aucun impayé ni promotion récente. |
| `C00207` | 83,02 % | Contrôle humain | Un seul incident et 41,78 MAD d’impayé. |
| `C00008` | 6,36 % | Suivi sans offre | Score inférieur au seuil de 19,17 % choisi sur la validation. |

![Tableau de bord Streamlit des 5 000 clients synthétiques](reports/captures/tableau-de-bord.png)

<details>
<summary>Voir la justification du diagnostic de C01650</summary>

![Diagnostic proposé et remise refusée pour C01650](reports/captures/decision-C01650.png)

</details>

## Tests et évaluation du GRU

Après la préparation, ouvrez un deuxième terminal PowerShell à la racine du projet. Les commandes utilisent directement l’interpréteur de `.venv`. Aucune activation PowerShell n’est nécessaire.

```powershell
.\lancer_application.bat --check
.\.venv\Scripts\python.exe -m pytest -q -W error
.\.venv\Scripts\python.exe -m scripts.verify_delivery
```

| Contrôle | Ce qu’il vérifie |
| --- | --- |
| `--check` | Présence des modules et fichiers nécessaires au démarrage |
| `pytest` | Séparation des clients, séquences, métriques, SHAP, règles, branches de l’agent et interface. Les tests d’intégration utilisent un PostgreSQL temporaire. |
| `scripts.verify_delivery` | Recalcul des 750 scores depuis les historiques, comparaison avec les résultats enregistrés et vérification de quatre décisions en aperçu |

La page **Performances IA** présente les résultats du test réservé, qui contient 149 départs sur 750 clients.

| Mesure | Résultat de référence | Lecture |
| --- | ---: | --- |
| ROC-AUC | 0,7182 | Capacité à classer un départ au-dessus d’un maintien |
| PR-AUC | 0,3947 | Précision moyenne (AP) sans interpolation |
| Recall@10% | 23,49 % | 35 des 149 départs figurent parmi les 75 premiers scores |
| Précision dans les 10 % | 46,67 % | 35 des 75 clients sélectionnés ont résilié |

[Rapport du GRU](reports/evaluation_gru.md) · [Métriques JSON](reports/metrics_gru.json) · [Explications SHAP](reports/explications_shap.md) · [Contrôle des quatre dossiers](reports/verification.json)

Pour recalculer une prédiction et son explication sans réentraîner le modèle, exécutez les deux commandes suivantes.

```powershell
.\.venv\Scripts\python.exe -m src.models.predict --customer-id C01650
.\.venv\Scripts\python.exe -m src.explainability.explain --customer-id C01650
```

Le [guide de reproduction](docs/reproduction.md) détaille la génération, l’entraînement, le calcul des métriques et les fichiers produits.

## Évaluation de l’agent avec Phoenix

Arize Phoenix est facultatif pour utiliser Streamlit. Les [résultats archivés](reports/agent_phoenix.json) permettent de consulter la comparaison sans installer le serveur. Pour la reproduire, conservez le projet préparé et ouvrez deux terminaux à sa racine.

**Terminal 1 — Serveur Phoenix.** Installez les [dépendances Phoenix](requirements-phoenix.txt) dans un environnement séparé. Aux lancements suivants, seule la dernière commande est nécessaire.

```powershell
py -3.13 -m venv .venv-phoenix
.\.venv-phoenix\Scripts\python.exe -m pip install --prefer-binary --no-compile -r .\requirements-phoenix.txt
.\.venv-phoenix\Scripts\python.exe -m pip check
.\.venv-phoenix\Scripts\python.exe -m scripts.phoenix_server
```

**Terminal 2 — Démonstration et comparaison.** Attendez que [Phoenix](http://127.0.0.1:6006) réponde. Utilisez ici l’environnement principal `.venv`.

```powershell
.\.venv\Scripts\python.exe -m scripts.evaluate_agent demo
.\.venv\Scripts\python.exe -m scripts.evaluate_agent compare
.\.venv\Scripts\python.exe -m scripts.evaluate_agent verify
```

- `demo` trace le cas C01650 dans **Tracing → Telecom-Retention**.
- `compare` crée deux expériences sur les mêmes 12 cas. Dans **Datasets & Experiments → Rétention → Experiments**, sélectionnez les versions A et B de même horodatage, puis **Compare**.
- `verify` relit la dernière comparaison locale et ses 96 notes. Il nécessite un premier `compare` sur ce poste. Ces commandes utilisent le mode aperçu de l’agent.

| Version | Décision | Justification | Parcours | Sécurité |
| --- | ---: | ---: | ---: | ---: |
| A · Remise seule | 10/12 | 10/12 | 3/12 | 12/12 |
| B · Diagnostic prioritaire et remise | 12/12 | 12/12 | 12/12 | 12/12 |

Les deux versions utilisent le même GRU. L’ajout du diagnostic change les cas 01 et 10. Le [protocole Phoenix](docs/evaluation_agent.md) distingue les dossiers PostgreSQL des cas de test contrôlés et explique chaque note.

![Comparaison des deux configurations dans Phoenix](reports/captures/phoenix-comparaison.png)

<details>
<summary>Voir la trace de la remise refusée à C01650</summary>

![Trace Phoenix de la vérification commerciale](reports/captures/phoenix-trace.png)

</details>

## Limites et documentation

Les données sont synthétiques et couvrent une seule période. SHAP indique comment les variables influencent une prédiction. Une contribution ne prouve pas la cause d’un départ. Les 12 cas évaluent le respect du catalogue. Mesurer l’effet d’une remise sur la fidélisation demanderait une expérience commerciale avec un groupe témoin.

| Ressource | Contenu |
| --- | --- |
| [Reproduction et dépannage](docs/reproduction.md) | Préparation manuelle, stockage local, variables et commandes de contrôle |
| [Simulation](docs/simulation.md) et [contrat](docs/contrat.md) | Variables, unités, hypothèses et échanges entre composants |
| [Architecture et graphe](docs/diagrammes.md) | Flux des données et branches LangGraph |
| [Backend Python](docs/backend.md) et [interface](docs/phase6.md) | Fonctions, parcours et journalisation |
| [Galerie des captures](reports/captures/README.md) | Écrans réels de Streamlit et de Phoenix |
| [Scénario et questions](docs/soutenance.md) · [Fiche imprimable](output/pdf/Fiche_de_soutenance.pdf) | Démonstration et préparation de l’oral |
| [Journal d’avancement](docs/avancement.md) | Étapes et vérifications du projet |
