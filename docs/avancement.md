# Journal d'avancement

## 26 décembre 2026 — Installation, lancement et vérification du dépôt

Le [README](../README.md) sépare la première installation de la relance de Streamlit. Il regroupe les quatre dossiers de démonstration, les commandes de test et les étapes de la comparaison Phoenix. Le [guide de reproduction](reproduction.md) détaille les sorties de chaque module, le mode PostgreSQL externe et les solutions aux erreurs de démarrage. Les commentaires de `.env.example`, `requirements.txt` et `requirements-phoenix.txt` précisent le rôle de chaque environnement. Les valeurs de configuration et les versions des dépendances restent identiques.

Commandes de contrôle sur le poste déjà préparé, depuis la racine du dépôt.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv-phoenix\Scripts\python.exe -m pip check
.\lancer_application.bat --check
.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short
.\.venv\Scripts\python.exe -m scripts.verify_delivery
.\.venv\Scripts\python.exe -m src.models.predict --customer-id C01650
.\.venv\Scripts\python.exe -m src.explainability.explain --customer-id C01650
.\.venv\Scripts\python.exe -m scripts.evaluate_agent verify
.\.venv\Scripts\python.exe -m scripts.check_release
```

- Les deux environnements passent `pip check`. Les installations simulées avec `--dry-run --no-index` ont confirmé que les paquets demandés sont déjà installés.
- Les 103 tests ont réussi en 48,45 s. Le contrôle de livraison a retrouvé les 750 scores avec un écart maximal nul et les quatre décisions en aperçu. C01650 reçoit un score de 90,99 %.
- Playwright a chargé les quatre graphiques du tableau de bord. PostgreSQL contient 5 000 clients, 30 000 relevés et neuf décisions sur ce poste. Le nombre de décisions dépend de l’utilisation locale.
- Phoenix a relu les 24 résultats, les 96 notes, les 285 segments de trace des expériences et les 14 de la démonstration.
- Le contrôle Git a recensé 126 fichiers candidats et quatre captures intégrées. Les liens locaux et les ancres du README, du guide de reproduction et du protocole Phoenix ont été vérifiés.

La reconstruction complète dans un clone vierge reste documentée au 22 décembre. Cette révision de la documentation utilise les poids et les expériences existants. Elle ne relance ni l’entraînement ni la création d’expériences. Prochaine vérification après publication, comparer le commit de la branche distante `main` à la révision locale.

## 22 décembre 2026 — Création du dépôt public

Le [dépôt GitHub du projet](https://github.com/Mohammeddaguagui/Telecom_Churn_AI)
utilise la branche `main`. Le README donne la commande de clonage et un accès direct
à la [présentation de 18 diapositives](../output/presentation/Soutenance_Phoenix.pptx).
Le dernier contrôle avant le premier envoi a confirmé 103 tests réussis en 22,56 s.
La sélection de 125 fichiers inclut `.gitattributes` afin que Git conserve
les PDF, les présentations et les captures à l’identique sous Windows.
Les données synthétiques et le modèle se reconstruisent avec `scripts.rebuild`
dans un clone vierge. Les serveurs Streamlit et Phoenix tournent localement.

## 22 décembre 2026 — Relance de Phoenix sous Windows

Le message Windows 10048 venait du démarrage d’une deuxième instance sur le port
gRPC 4317. L’instance existante répondait déjà sur 6006. Le lanceur
`scripts/phoenix_server.py` reconnaît maintenant Phoenix via sa réponse de santé
et son en-tête de version. Si un autre service occupe un port, il l’indique avant
les migrations. Le [guide de démonstration](evaluation_agent.md) précise la marche à suivre.

```powershell
Set-Location -LiteralPath 'C:\AI-Projects\Telecom_Churn_AI'
.\.venv-phoenix\Scripts\python.exe -m scripts.phoenix_server
.\.venv\Scripts\python.exe -m scripts.evaluate_agent verify
.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short
.\.venv\Scripts\python.exe -m scripts.check_release
```

La relance réelle affiche le lien et laisse le même processus actif. Les 24
résultats, 96 notes et 285 spans des expériences ainsi que les 14 spans de la
démo sont toujours lisibles. La suite compte désormais 103 tests réussis en
21,52 s, dont quatre nouveaux dans `tests/test_phoenix_server.py`. Le contrôle
Git recense 124 fichiers candidats. Aucun redémarrage à froid pendant ce correctif.
Pour la suite, ouvrir Phoenix et sélectionner la paire d’expériences de référence.

## 22 décembre 2026 — Reproductibilité, évaluation de l’agent et soutenance

### Dépôt et reconstruction

- Dépôt local sur `main` sans commit, fichier indexé ni distant. Aucun historique à réécrire. Le contrôle des candidats Git et le passage à blanc ont retrouvé 123 fichiers. Les quatre captures intégrées au README et les documents liés sont présents. Le contrôle de motifs et la revue des alertes n’ont pas révélé de secret dans la sélection. Les références à un jeton de demande dans les exemples sont des appels à `new_request_id()`. Ce contrôle ne constitue pas une garantie générale de détection.
- `.gitignore` écarte les consignes personnelles, les fichiers de révision, les deux environnements, la configuration privée, les bases, les journaux, les traces, les archives, les caches, les données et les poids. Le modèle `.env.example`, les dossiers vides nécessaires, le code et les supports de soutenance restent disponibles. Aucun ajout à l’index, commit, changement de visibilité, envoi GitHub ni remise Classroom.
- Premier essai dans un dossier séparé avec uniquement les 107 fichiers candidats au début du travail. Création de son propre environnement Python 3.13.4 et installation par `requirements.txt`. Exécution de la chaîne détaillée dans le [README](../README.md), génération des 30 000 lignes, préparation, contrôle court puis entraînement complet, prédictions, évaluation, SHAP et PostgreSQL portable sans base copiée. Chrome a chargé le tableau de bord de 5 000 clients et les cinq graphiques de la page des performances sur le port temporaire 8526.
- Second essai dans une autre copie sans artefacts, avec l’interpréteur installé lors du premier essai. Le nouveau `scripts/rebuild.py` a enchaîné toutes les commandes jusqu’au contrôle du lanceur. Sur le projet déjà préparé, il s’arrête avant toute modification. Les deux reconstructions ont donné l’empreinte SHA-256 `4a6bc299e2a3af64ed5d8f6f93616669347189ea2d456f8ad607bed9198a621d`, identique aux poids de la démo. Sur le test de 750 clients, écart maximal nul avec les prédictions archivées. Rappel 35/149 et précision 35/75 au premier décile.

### Phoenix et comparaison

- `src/backend.py` et `src/agent/graph.py` acceptent un observateur facultatif. `src/business/policy.py` expose le contrôle d’une seule offre. Le graphe ordinaire conserve l’ordre du catalogue, le seuil et les branches. Le site n’installe aucun exporteur.
- `src/benchmark/` regroupe les cas, les versions, le traçage, les quatre évaluateurs et l’accès REST local. `scripts/phoenix_server.py` démarre Phoenix 23.2.0 depuis un environnement séparé défini par `requirements-phoenix.txt`. Ports 6006 et 4317 vérifiés sur 127.0.0.1. Le lancement du serveur a produit des avertissements de migration SQLite et de prise en charge facultative d’AWS. Aucun service AWS ni juge LLM utilisé.
- `scripts/evaluate_agent.py` exécute la démo, la comparaison et le contrôle de persistance. Les 12 réponses de référence ont été écrites avant la première expérience. Les cas 06 à 11 utilisent un dépôt en mémoire, avec le vrai GRU et SHAP dès que l’historique est valide. Au cas 12, une incohérence est injectée dans le score explicatif de C01650. Le contrôle confirme aussi l’absence de C99999. Aucun historique modifié dans PostgreSQL ou dans les CSV.
- Le premier passage `20261222-150956` a révélé une erreur du contrôle de parcours sur les cas 07 à 10. Pandas convertissait un solde entier nul en décimal. La vérification conserve désormais l’empreinte du dossier brut et compare aussi celle du tableau homogène transmis aux outils. Les premières expériences restent visibles. Nouvelle exécution complète sur le même jeu, sans modification des décisions de référence, du modèle ni des règles.
- Série retenue `20261222-151101`, expériences 3 et 4. A et B obtiennent respectivement 10 et 12 décisions exactes, 12 et 12 sécurités conformes, 10 et 12 justifications valides, 3 et 12 parcours complets sur 12. A n’appelle jamais le diagnostic, B l’appelle neuf fois. Aucune offre interdite et aucun échec technique. Médianes de 356,632 et 330,688 ms. Le journal métier est resté à neuf décisions.
- Après arrêt gracieux et redémarrage du serveur, la relecture HTTP a confirmé les 24 résultats, 96 annotations de code et 285 spans, ainsi que les 14 spans de la démo C01650. Chrome a affiché la comparaison et le détail de la remise refusée. Le [bilan JSON](../reports/agent_phoenix.json) et le [guide de démonstration](evaluation_agent.md) reprennent les résultats. Les captures de secours sont dans [la galerie](../reports/captures/README.md).

### Tests et documents

- Avant modification, 69 tests réussis. Après ajout de `tests/test_benchmark.py`, 99 tests réussis avec avertissements traités comme erreurs en 40,95 s puis en 29,28 s. Les tests du banc d’essai ont des scores contrôlés. Les expériences Phoenix ont réellement utilisé le modèle et les outils. Les tests PostgreSQL utilisent leur propre cluster temporaire. Le contrôle Chrome final des six pages de Streamlit, avec traçage désactivé, a réussi à 1 450 pixels de largeur.
- Le [PowerPoint actualisé](../output/presentation/Soutenance_Phoenix.pptx) conserve l’original à part. Les 18 diapositives ont été ouvertes et rendues dans PowerPoint 16.0, les notes et les sources vérifiées. Les cinq tableaux ont été édités puis relus sur une copie de test. Le graphique des consommations reste natif. `README.md`, `docs/soutenance.md`, `docs/evaluation_agent.md`, ce journal et `reports/captures/README.md` décrivent les supports et les vérifications.

### Commandes depuis la racine dans PowerShell

Uniquement dans un clone vierge pour le premier bloc. Pour reproduire la préparation manuelle, le README détaille les modules exécutés par la reconstruction.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.rebuild
py -3.13 -m venv .venv-phoenix
.\.venv-phoenix\Scripts\python.exe -m pip install --prefer-binary --no-compile -r requirements-phoenix.txt
```

Après installation, contrôles locaux et lancement de Phoenix dans le premier terminal.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv-phoenix\Scripts\python.exe -m pip check
.\lancer_application.bat --check
.\.venv\Scripts\python.exe -m scripts.verify_delivery
.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short
.\.venv\Scripts\python.exe -m scripts.check_release
git add --dry-run --all
.\.venv-phoenix\Scripts\python.exe -m scripts.phoenix_server
```

Dans un autre terminal, pour une nouvelle paire de résultats, puis pour le site. La série de référence a utilisé `--report reports/agent_phoenix.json`. La commande ci-dessous préserve cette copie.

```powershell
.\.venv\Scripts\python.exe -m scripts.evaluate_agent demo
.\.venv\Scripts\python.exe -m scripts.evaluate_agent compare
.\.venv\Scripts\python.exe -m scripts.evaluate_agent verify
.\lancer_application.bat
```

Après démarrage de Streamlit et installation facultative de Playwright selon [le guide](phase6.md), contrôle en lecture dans un terminal dédié.

```powershell
$env:PYTHONPATH = (Resolve-Path .local\test-browser).Path
.\.venv\Scripts\python.exe tests/browser_check.py --width 1450
```

### Limites et suite

Vérification locale sous Windows, sans clone depuis un distant, sans autre système d’exploitation ni test de visibilité publique. Le projet n’a pas été mis en ligne. Les durées sont propres au poste et les douze cas ciblés ne mesurent aucun effet sur les départs réels. Prochaine étape pour le binôme après décision de publication, relire la sélection Git et préparer le premier commit sur `main`. Message proposé « Préparer la démo Telecom et comparer les agents de rétention avec Phoenix ».

## 16 décembre 2026 — Phase 7 terminée, livraison locale prête

### Supports du binôme

- [Rapport de projet](../output/pdf/Rapport_Telecom_Retention_AI.pdf) en six pages et
  [présentation PowerPoint](../output/presentation/Soutenance_Projet_4.pptx) de 11 diapositives.
  Les notes présentent les preuves et les interventions proposées.
- [Fiche de répétition](../output/pdf/Fiche_de_soutenance.pdf), [scénario de huit minutes et
  vingt questions avec réponses](soutenance.md). Le temps et les rôles sont indicatifs.
- [Deux diagrammes Mermaid](diagrammes.md) et rendus dans `reports/figures/architecture.png`
  et `reports/figures/agent.png`. Les deux définitions ont été analysées et rendues
  avec Mermaid 11.17.2 installé localement pour la documentation.
- [Onze captures commentées](../reports/captures/README.md) dans `reports/captures/`.
  Elles montrent les six pages et trois décisions prises dans un cluster temporaire.
- Ajout de `scripts/__init__.py`, `scripts/verify_delivery.py`, `scripts/capture_demo.py`
  et [reports/verification.json](../reports/verification.json). Mise à jour du README,
  de ce journal et de `.gitignore`. Aucun changement dans les poids, les règles ou
  le code de l'application pendant cette phase.
- Archive locale `output/Telecom_Retention_AI.zip` avec fichiers du projet, données
  synthétiques, poids, rapports et empreintes SHA-256. Le ZIP reste hors Git, comme
  les données et les poids. Il exclut `.env`, la base locale, les caches et `.venv`.

### Commandes de reproduction sous PowerShell

```powershell
Set-Location -LiteralPath 'C:\AI-Projects\Telecom_Churn_AI'
.\lancer_application.bat --check
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q -W error --tb=short
.\.venv\Scripts\python.exe -m scripts.verify_delivery
```

L'option `--output reports/verification.json` a servi à consigner le premier contrôle.
La [galerie](../reports/captures/README.md) donne les commandes du contrôle Chrome
facultatif. Utiliser `.\lancer_application.bat` pour répéter le parcours depuis l'interface.

### Résultats constatés

- Prérequis présents, aucune dépendance incohérente. Deux passages de pytest,
  69 réussites en 29,58 s puis 69 en 32,94 s, sans test ignoré.
- Le GRU `gru-4a6bc299e2a3` reproduit les 750 scores depuis les historiques bruts
  avant lecture des réponses. Écart maximal nul. Les deux contrôles produisent le
  même JSON. PR-AUC par AP 0,3947, ROC-AUC 0,7182, rappel à 10 % de 23,49 %
  (35 sur 149) et précision à 10 % de 46,67 % (35 sur 75).
- LangGraph a rejoué quatre dossiers en aperçu. Le contrôle Chrome a exécuté
  trois demandes sur une base initialement vide. C02789 obtient une recommandation
  de remise, C01650 un diagnostic avec remise refusée et C00207 un contrôle humain.
  Trois lignes restent après actualisation. Aucun envoi ni écriture de démonstration
  dans le journal du binôme.
- Vérification visuelle des dix pages PDF, des captures et des rendus des onze
  diapositives réimportées. Contrôle des notes et des valeurs mensuelles du graphique
  modifiable. Les liens locaux et le contenu de l'archive sont contrôlés lors de la préparation.

### Limites et dernière étape

Les données sont simulées. Le classement ne mesure pas les départs évités.
Les consignes du dépôt servent de référence, les deux fichiers originaux du professeur
ne figurent pas dans ce dossier. Aucune validation de l'enseignant ni remise externe.
L'installation sur un autre PC, PowerPoint natif et le vidéoprojecteur restent à
vérifier. Répéter la démonstration en binôme avant la livraison prévue le 19 décembre.

## 16 décembre 2026 — Phase 6 terminée

### Application et fichiers

Les six pages de **Telecom Retention AI** sont reliées au backend local.
Le [guide d'utilisation](phase6.md) décrit le parcours et les limites du système.

- Création de `.streamlit/config.toml`, `lancer_application.bat`, du paquet `app`
  avec `__init__.py`, `main.py`, `launch.py`, `services.py`, `components.py`,
  `decision_details.py`, `charts.py` et `style.css`.
- Création de `app/views/__init__.py`, `dashboard.py`, `customers.py`,
  `analysis.py`, `agent.py`, `decisions.py` et `performance.py`.
- Extension de `src/backend.py`, `src/database/repository.py` et `src/agent/risk.py`
  pour la lecture groupée, les scores par lots, les métadonnées, le suivi du graphe
  et le décompte des offres. Conservation du contrôle des règles et de la clé unique
  de demande PostgreSQL. Aucun entraînement ni changement des poids.
- Mise à jour de `requirements.txt` avec Streamlit 1.68.0 et Plotly 7.2.0.
  Playwright 1.66.0 et greenlet 3.5.6 sont isolés dans `.local/test-browser`
  pour le contrôle Chrome facultatif.
- Ajout de `tests/test_app.py`, de `tests/browser_check.py` et de `docs/phase6.md`.
  Mise à jour de `tests/test_postgres.py`, `README.md`, `docs/backend.md` et de ce journal.

### Vérifications observées

```powershell
Set-Location -LiteralPath 'C:\AI-Projects\Telecom_Churn_AI'
.\lancer_application.bat --check
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q -W error
.\.venv\Scripts\python.exe -m app.launch --no-browser
```

La dernière commande lance le site si le port est libre. Le contrôle navigateur
s'exécute dans un second terminal avec les commandes du [guide](phase6.md).

- Prérequis présents, dépendances cohérentes, **69 tests réussis en 20,61 s**
  lors du dernier passage, sans échec ni test ignoré. Les 61 tests précédents
  restent inclus. Un premier contrôle de date supposait un décalage horaire
  incorrect en décembre. Le cas de passage à minuit utilise désormais une date
  de juin vérifiée dans les données de fuseau horaire installées.
- AppTest a parcouru les six pages, la recherche, les prédictions, les dix facteurs
  SHAP, les dates du journal et LangGraph. Dans un vrai PostgreSQL temporaire,
  C00207 a reçu un contrôle humain sans offre. Une seule décision a été ajoutée
  malgré les réexécutions et l'ouverture d'une nouvelle session. Un dossier incomplet
  a interrompu la validation et évité le calcul du score. Les pannes d'initialisation
  du modèle et de PostgreSQL ont aussi été simulées séparément.
- La version `gru-4a6bc299e2a3` a évalué 5 000 clients et 30 000 relevés. Risque
  moyen de 20,74 %, 1 936 risques élevés au seuil de validation de 19,17 %.
  Le repère visuel de 10 % ne change pas le graphe. Sur les 750 clients du test,
  ROC-AUC 0,7182, PR-AUC par précision moyenne 0,3947 et Recall@10% 23,49 %.
- Serveur démarré sur [127.0.0.1:8501](http://127.0.0.1:8501), santé confirmée
  après les tests. Le canal de contrôle du bureau était indisponible. Le navigateur
  Chrome en mode sans fenêtre a permis la vérification visuelle des six pages,
  avec des passages à 1 440, 1 280 et 1 366 pixels de large. Les icônes initialement
  masquées et les marges de navigation ont été corrigées. Dernier parcours à
  1 366 pixels avec recherche, deux refus, export CSV et aucune erreur JavaScript.

### Limites et suite

Données synthétiques, explications locales uniquement et application réservée au
poste local. La console Windows a signalé des déconnexions de socket 10054 pendant
les contrôles de navigateur, sans interruption du service ni erreur visible dans
les pages. Le double-clic depuis l'Explorateur, l'ouverture dans le navigateur par
défaut et le rendu sur le vidéoprojecteur n'ont pas été testés. Le lanceur a été
contrôlé depuis PowerShell et le serveur a été lancé sans ouverture automatique.

Aucun blocage de la phase 6. Prochaine tâche sur demande de Mohammed uniquement,
préparer la livraison et la soutenance en phase 7.

## 16 décembre 2026 — Correctif des tests PostgreSQL sous Windows

Le terminal de Mohammed a signalé 56 réussites et 5 erreurs au démarrage
du cluster partagé par les tests PostgreSQL. Le résumé ne contenait pas le
message complet du sous-processus. Dans la session standard, Windows a refusé
l'accès au dossier temporaire de cette exécution et à certains fichiers du
cache. Un nouvel essai a reproduit une erreur de nettoyage sur `pytest-current`.

- `conftest.py` et `pytest.ini` isolent les fichiers temporaires et les caches
  de pytest entre sessions Windows standard et administrateur.
- `tests/test_postgres.py` crée un dossier unique sous le dossier temporaire
  de l'utilisateur. Il hérite des droits de ce dossier sous Windows, puis
  est retiré après l'arrêt du serveur de test. La base de démonstration reste intacte.
- `src/database/local.py` restitue le diagnostic du processus PostgreSQL en cas
  d'échec. Une option volontairement invalide passée à `initdb` en répertoire
  temporaire a permis de vérifier cet affichage.

Contrôles dans une fenêtre PowerShell standard, sans droits administrateur.

```powershell
Set-Location -LiteralPath 'C:\AI-Projects\Telecom_Churn_AI'
.\.venv\Scripts\python.exe -m pytest -q tests/test_postgres.py -W error --tb=short
.\.venv\Scripts\python.exe -m pytest -q -W error
```

Résultats observés sur ce poste, 5 tests PostgreSQL réussis puis 61 tests
réussis en 25,53 s avec code de sortie 0. Le mode administrateur n'a pas été
testé. La phase 6 reste à démarrer sur demande.

## 16 décembre 2026 — Phase 5 terminée

### Backend et fichiers

- PostgreSQL 17.9 local fourni par `pgembed` 0.2.0. Installation dans `.venv` de
  psycopg avec binaires 3.3.10, python-dotenv 1.2.4 et LangGraph 1.3.3.
  Mise à jour de `requirements.txt`, `.env.example` et `.gitignore`.
- Ajout de `src/database/local.py`, `schema.sql`, `setup.py` et `repository.py`.
  Le fichier privé `.env` et le cluster `.local/pgdata` sont exclus de Git.
  Aucun service Windows ajouté, aucune donnée antérieure supprimée.
- Ajout du [catalogue versionné](../config/offers.json), de `src/business/policy.py`,
  `src/agent/risk.py`, `src/agent/graph.py` et [src/backend.py](../src/backend.py).
  Le backend permet en Python la consultation du tableau de bord, la recherche, les fiches
  et les historiques, le calcul GRU et SHAP, les règles, les recommandations LangGraph,
  la consultation du journal PostgreSQL et les performances du modèle.
- Ajout de `tests/test_agent.py`, `tests/test_postgres.py` et du
  [guide du backend](backend.md). Mise à jour du [contrat](contrat.md),
  du `README.md` et de ce journal. Aucune interface développée.

### Commandes de vérification dans PowerShell

Les données préparées et les poids locaux des phases précédentes sont requis.
Le premier appel au backend sait démarrer PostgreSQL et charger une base vide.
Les commandes suivantes servent à reproduire les contrôles de développement.

```powershell
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r .\requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m src.database.setup
.\.venv\Scripts\python.exe -m src.database.setup
.\.venv\Scripts\python.exe -m pytest -q tests/test_agent.py tests/test_postgres.py -W error
.\.venv\Scripts\python.exe -m pytest -q -W error
.\.venv\Scripts\python.exe -c "from src.backend import open_backend; api = open_backend(); print(api.dashboard()); print(api.recommend('C01650')['justification']); print(api.decisions(limit=2))"
git check-ignore -v .env .local/pgdata/PG_VERSION .local/postgres.log
git status --short --branch -uall
```

### Résultats observés

Le premier import a ajouté 5 000 clients et 30 000 observations. Le second a ajouté
zéro client et zéro observation. Deux offres sont conservées sous `retention-v1`.
Les poids `gru-4a6bc299e2a3` et les prédictions de phase 3 ont conservé leurs empreintes.

Deux recommandations sur données synthétiques ont été calculées, enregistrées puis
relues après redémarrage du serveur local. Chaque ligne contient notamment dix facteurs
SHAP, quatre règles évaluées, les versions, l'horodatage et la justification.
Une nouvelle soumission avec les mêmes identifiants a conservé deux lignes.

| Client | Score | Décision observée | Identifiant de demande |
| --- | ---: | --- | --- |
| C02789 | 73,23 % | Remise proposée, 74 mois, solde nul et aucune promotion récente | `51dc2775-d2a1-5a6f-8f1d-f50f8ab3aa95` |
| C01650 | 90,99 % | Remise refusée pour 86,80 MAD d'impayé, diagnostic proposé pour deux incidents | `32793ae0-5118-5efd-8b5d-0cf5b8f4c012` |

Les aperçus de C00008 (suivi), C00207 (contrôle humain) et C99999 (absent)
n'ont pas écrit dans le journal du projet. Aucune offre appliquée, aucun client contacté.

### Tests, incidents et limites

La première initialisation de PostgreSQL a échoué car `initdb` traitait le tiret
comme un nom de fichier. Un fichier temporaire dans `.local`, supprimé automatiquement,
a résolu le problème. Les sorties du processus de démarrage ont ensuite été
redirigées pour éviter une attente sous Windows. Arrêt et redémarrage vérifiés.

- 16 tests métier et LangGraph avec dépôt et scores simulés. Les cas comprennent
  les limites commerciales, les valeurs absentes et l'échec d'écriture simulé.
- 5 tests d'intégration sur un autre cluster PostgreSQL réel, temporaire, avec
  le GRU sauvegardé et SHAP. Couverture de l'import, de la relecture, des branches,
  d'un historique incomplet, de deux demandes concurrentes, d'un impayé apparu
  entre calcul et sauvegarde, de l'arrêt réel du serveur puis de la reprise.
- 21 tests ciblés et **61 tests au total réussis**, avertissements traités comme
  erreurs. Aucun conflit détecté par `pip check`.

Pas de blocage de phase 5. Le mode externe sur un autre serveur et le parcours
dans un navigateur ne sont pas testés. La politique reste simulée. La prochaine tâche
est la phase 6, sur demande, pour relier Streamlit au backend et tester tous les
parcours web sans terminal, y compris l'absence de doublons au rafraîchissement.

## 16 décembre 2026 — Phase 4 terminée

### Réalisation

- Installation de SHAP 0.54.1 dans `.venv` et mise à jour de `requirements.txt`.
  Le GRU de phase 3 a été rechargé sans réentraînement.
- Ajout de `src/explainability/shap_gru.py` pour le calcul et de
  `src/explainability/explain.py` pour la commande et le graphique.
  Ajout de `tests/test_explainability.py`. Mise à jour de `README.md`, du
  [contrat d'intégration](contrat.md) et de ce journal.
- Création du [rapport SHAP](../reports/explications_shap.md) et de la
  [figure comparative](../reports/figures/contributions_shap.png).
  Les contributions détaillées et les identifiants de référence restent dans
  `data/processed/shap_explanations.json`, ignoré par Git.

### Commandes PowerShell

Depuis la racine, avec les données de phase 2 et le modèle sauvegardé de phase 3,
la commande sans identifiant régénère les quatre explications et leur graphique.

```powershell
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r .\requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m src.explainability.explain --customer-id C01650
.\.venv\Scripts\python.exe -W error -m src.explainability.explain
Get-FileHash -LiteralPath .\data\processed\shap_explanations.json -Algorithm SHA256
.\.venv\Scripts\python.exe -m pytest -q tests/test_explainability.py -W error
.\.venv\Scripts\python.exe -m pytest -q -W error
git check-ignore -v data/processed/shap_explanations.json
git status --short --branch -uall
```

### Résultats et limites

La référence de 20,66 % est la moyenne des scores de 32 historiques d'entraînement
tirés sans remise avec la graine 42. Les 32 identifiants sont absents de la validation
et du test. Le masquage regroupe les trois indicateurs de contrat par mois.
Les 60 contributions obtenues par permutations se répartissent sur six mois et dix
variables. Le GRU reçoit toujours six mois et douze entrées par mois.

| Client | Score | Facteur principal | Contribution en points |
| --- | ---: | --- | ---: |
| C01650 | 90,99 % | Réclamations | +18,23 |
| C02789 | 73,23 % | Réclamations | +28,66 |
| C00008 | 6,36 % | Promotion récente | −3,91 |
| C00006 | 14,09 % | Internet | −17,38 |

L'écart maximal de reconstruction est de 2,97 × 10⁻⁸, sous la tolérance de 10⁻⁶.
Les scores concordent avec les prédictions de phase 3 à la même tolérance. Les
empreintes des poids et du fichier de scores sont inchangées. Deux exécutions
ont produit le même JSON, d'empreinte SHA-256
`4edff95b88e38a809830916ed90faf4b44fdbcb45dd5a3cd8cae2f90f1fac6e9`.

`pip check` ne détecte aucun conflit. Les 40 tests passent, dont cinq nouveaux
contrôles pour SHAP. Les contributions sont des estimations locales sur des données
synthétiques. Elles décrivent le score sans démontrer une cause de résiliation.

Aucun blocage. Les tests PostgreSQL, de règles commerciales, de LangGraph et
d'interface restent à réaliser. La prochaine tâche en phase 5 est de vérifier
la disponibilité de PostgreSQL et de préparer le stockage local selon le contrat.

## 16 décembre 2026 — Phase 3 terminée

### Réalisation

- Mise à jour de `requirements.txt`, du `README.md` et de ce journal.
  Installation de PyTorch 2.15.0+cpu dans `.venv` pour le processeur Intel.
- Ajout de `config/gru.json`, `src/models/gru.py`, `train.py` et `predict.py`.
  Sauvegarde locale dans `models/gru` des poids `model.pt`, de `config.json`,
  de `metadata.json` et de `preprocessor.joblib`.
- Ajout de `src/evaluation/metrics.py`, `evaluate.py`, `plots.py`,
  `tests/test_gru.py` et `tests/test_metrics.py`.
- Les scores seuls et la comparaison avec les cibles sont séparés dans
  `data/processed/test_scores.csv` et `data/processed/test_comparison.csv`.
  Les poids et ces fichiers individuels restent hors Git.
- Le [rapport](../reports/evaluation_gru.md) regroupe le protocole, les erreurs
  observées et les deux courbes dans `reports/figures`. Les résultats exploitables
  sont dans `reports/entrainement_gru.csv`, `reports/selection_gru.json` et
  `reports/metrics_gru.json`.

### Commandes PowerShell

Les données de la phase 2 sont nécessaires. Le premier bloc reproduit l'expérience
et remplace ses sorties locales. Pour vérifier le modèle déjà sauvegardé, utiliser
uniquement le second bloc.

```powershell
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r .\requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m src.models.train --smoke
.\.venv\Scripts\python.exe -m src.models.train
.\.venv\Scripts\python.exe -m src.models.predict
Get-Content -LiteralPath .\data\processed\test_scores.csv -TotalCount 6
Get-FileHash -LiteralPath .\data\processed\test_scores.csv -Algorithm SHA256
.\.venv\Scripts\python.exe -W error -m src.evaluation.evaluate
```

```powershell
.\.venv\Scripts\python.exe -m src.models.predict --customer-id C00008
Import-Csv .\data\raw\targets.csv | Where-Object customer_id -eq 'C00008'
.\.venv\Scripts\python.exe -m pytest -q -W error
git status --short --branch -uall
```

### Résultats et contrôles

Le contrôle court a transformé 64 séquences de six mois et douze variables en
64 logits puis en 64 scores. Deux mises à jour ont modifié les poids du GRU
(perte moyenne de 0,629340). L'entraînement complet est reparti de poids neufs.

La validation a retenu 16 unités à l'époque 11 sur 30, avec une AP de 0,4512.
Le seuil de 0,191673 maximise le F1 de validation (0,4233). L'écart maximal
après rechargement sur les 750 scores de validation est nul.

Le modèle `gru-4a6bc299e2a3` a produit les 750 scores du test avant comparaison
aux cibles. Leur empreinte SHA-256 est
`cde74bafda1aada1e1b043286bb022663203a763808dfd9d70730b2dc363a49d`.
La relecture des historiques sans cibles reproduit ces scores avec un écart maximal
nul sur ce poste. Les métriques ont également été recalculées depuis les deux CSV
de scores et de cibles et concordent à la précision numérique près.

- Test de 750 clients dont 149 départs et 601 maintiens, prévalence de 19,87 %.
- PR-AUC par précision moyenne non interpolée de 0,3947 et ROC-AUC de 0,7182.
- 35 départs parmi les 75 premiers, Recall@10% de 23,49 % et précision de 46,67 %.
- Au seuil F1, 99 vrais positifs, 202 faux positifs, 399 vrais négatifs et 50 faux négatifs.
- Deux avertissements pandas concernant la lecture des scores et le contrôle d'unicité
  ont été corrigés. La nouvelle évaluation donne les mêmes résultats. `pip check`
  ne signale aucun conflit et les 35 tests passent avec les avertissements traités
  comme erreurs.

### Limites et suite

Aucun blocage. Le test synthétique a servi à l'évaluation finale et doit rester
hors du réglage des paramètres. Aucune validation sur données réelles. SHAP,
PostgreSQL, l'agent et l'interface restent à vérifier dans les phases suivantes.
La prochaine tâche est d'expliquer en phase 4 quelques scores du GRU sauvegardé
avec SHAP et un petit échantillon de référence issu de l'entraînement.

## 16 décembre 2026 — Phase 2 terminée

### Réalisation

- Ajout de `src/data/schema.py` pour les contrôles, `simulate.py` pour la génération,
  `prepare.py` pour la séparation et les séquences, `analysis.py` pour l'exploration
  et `pipeline.py` pour lancer l'ensemble.
- Ajout de `tests/test_data.py`, [hypothèses de simulation](simulation.md),
  [contrat d'intégration](contrat.md), [rapport d'entraînement](../reports/analyse_entrainement.md)
  et [graphique des usages](../reports/figures/usages.png). Mise à jour de
  `README.md` et de ce journal. Aucune nouvelle installation.
- Fichiers locaux exclus de Git dans `data/raw` (`history.csv`, `targets.csv`)
  et `data/processed` (`train.npz`, `validation.npz`, `test.npz`,
  `metadata.json`, `preprocessor.joblib`).

### Commandes exécutées et vérifications reproductibles

Dans PowerShell, depuis la racine du projet, le bloc suivant régénère les fichiers
puis vérifie que leurs empreintes restent identiques au second passage.

```powershell
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m src.data.pipeline
$paths = 'data/raw/history.csv','data/raw/targets.csv','data/processed/train.npz','data/processed/validation.npz','data/processed/test.npz','data/processed/preprocessor.joblib','data/processed/metadata.json','reports/analyse_entrainement.md','reports/figures/usages.png'
$before = Get-FileHash -LiteralPath $paths -Algorithm SHA256
.\.venv\Scripts\python.exe -m src.data.pipeline
$after = Get-FileHash -LiteralPath $paths -Algorithm SHA256
Compare-Object -ReferenceObject $before -DifferenceObject $after -Property Path,Hash
.\.venv\Scripts\python.exe -m pytest -q
Import-Csv .\data\raw\history.csv | Where-Object customer_id -eq 'C00001' | Format-Table month_end,internet_gb,call_minutes,payment_delay_days,outstanding_mad
git status --short --branch -uall
git check-ignore -v data/raw/history.csv data/raw/targets.csv data/processed/train.npz data/processed/validation.npz data/processed/test.npz data/processed/preprocessor.joblib data/processed/metadata.json
```

### Résultats observés

- Graine 42, 30 000 relevés de janvier à juin 2026 et 5 000 cibles de juillet.
  Calendrier complet, aucune valeur manquante, aucun doublon client-mois,
  bornes et couverture des cibles vérifiées.
- Entraînement de forme `(3500, 6, 12)`, validation et test de forme `(750, 6, 12)`
  chacun. Aucun identifiant partagé. Les transformations sont ajustées uniquement
  sur les 21 000 lignes d'entraînement. La relecture du prétraitement local
  reproduit exactement la séquence du client fictif C00001.
- Entraînement uniquement, 629 résiliations sur 3 500 clients (17,97 %).
  Entre janvier et juin, la consommation Internet moyenne des clients qui résilient
  passe de 40,43 à 29,77 Go. Le simulateur favorise cette association.
- Les neuf empreintes SHA-256 sont identiques entre les deux exécutions.
  `Compare-Object` ne renvoie aucune différence. Le JSON fictif du contrat est lisible.
  Les sept fichiers de données et de transformation sont ignorés par Git.
- `pip check` ne détecte aucun conflit. Les 22 tests ont réussi, dont 15 pour les
  données. Le contrôle complet relit les fichiers produits dans un dossier temporaire.

### Limites et suite

Aucun blocage pour la phase 2. Aucune performance n'a été calculée sur le test réservé.
L'entraînement, l'évaluation prédictive et les tests de l'agent restent à exécuter.
La prochaine tâche de phase 3 est de préparer PyTorch sur CPU, puis de vérifier
les dimensions d'un petit GRU sur un lot d'entraînement.

## 16 décembre 2026 — Phase 1 terminée

Au départ, seul `AGENTS.md` était présent. Aucun dépôt Git ne couvrait le projet.
L'environnement local est prêt. Aucune donnée ni aucun modèle n'ont été générés.

### Environnement observé

| Élément | Résultat |
| --- | --- |
| Interpréteur du projet | `C:\AI-Projects\Telecom_Churn_AI\.venv\Scripts\python.exe` |
| Python et pip | CPython 3.13.4 64 bits, pip 25.1.1 |
| Git | 2.54.0.windows.1, dépôt local sur `main`, aucun commit ni envoi |
| Processeur | Intel Core i5-1335U, 12 processeurs logiques visibles |
| Mémoire physique | 15,65 Gio utilisables, dont 6,97 Gio disponibles lors du relevé |
| Carte graphique détectée | Intel Iris Xe Graphics, pilote 31.0.101.5186 |
| Disque C | 90,21 Gio libres sur 475,55 Gio avant installation |

### Fichiers et vérifications

- Création des 16 dossiers demandés. Les 9 fichiers `__init__.py` couvrent
  `app`, `src` et les sept sous-dossiers de `src`.
- Ajout de `.gitkeep` dans `data/raw`, `data/processed`, `notebooks`, `models`,
  `config` et `reports/figures` pour conserver ces dossiers vides dans Git.
- Création de `README.md`, `requirements.txt`, `.env.example` sans secret,
  `.gitignore`, `tests/test_environment.py` et `docs/avancement.md`.
- Installation dans `.venv` des six dépendances directes et de leurs dépendances
  automatiques. Versions vérifiées puis fixées dans `requirements.txt` pour
  NumPy 2.5.5, pandas 3.1.2, Matplotlib 3.11.2, seaborn 0.13.2,
  scikit-learn 1.10.0 et pytest 9.2.0.
- `pip check` ne détecte aucun conflit. Les 7 tests ont réussi deux fois,
  dont un dernier passage en 2,15 s après contrôle hors ligne des versions fixées.
- Git ignore les secrets locaux, l'environnement, les caches, les données et les poids.
  Le fichier `.env.example`, les marqueurs de dossiers et le code de `src/models`
  restent visibles. Les chemins de données et de poids utilisés avec
  `git check-ignore` sont fictifs.

### Commandes PowerShell

La préparation initiale a inclus `git init -b main` et `python -m venv .venv`.
Le [README](../README.md) donne les instructions d'installation. Pour reproduire
les contrôles à la racine du projet dans le terminal de VS Code, exécuter ce bloc.

```powershell
python --version
python -m pip --version
git --version
.\.venv\Scripts\python.exe -m pip --version
.\.venv\Scripts\python.exe -m pip install --no-index --only-binary=:all: -r .\requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q -s
git status --short --branch
git check-ignore -v .env .venv/Scripts/python.exe .pytest_cache/ data/raw/clients.csv data/processed/test.npy models/gru.pt
```

Pour contrôler le matériel et la structure sous Windows PowerShell, exécuter ce second bloc.
Les quantités disponibles varient selon les applications ouvertes.

```powershell
Get-ItemProperty -Path 'HKLM:\HARDWARE\DESCRIPTION\System\CentralProcessor\0' | Select-Object ProcessorNameString
[Environment]::ProcessorCount
Add-Type -AssemblyName Microsoft.VisualBasic
$computer = New-Object Microsoft.VisualBasic.Devices.ComputerInfo
$computer | Select-Object TotalPhysicalMemory,AvailablePhysicalMemory
Get-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}\0*' | Select-Object DriverDesc,DriverVersion
[System.IO.DriveInfo]::new('C:\') | Select-Object AvailableFreeSpace,TotalSize
$folders = 'data/raw','data/processed','notebooks','src/data','src/models','src/evaluation','src/explainability','src/agent','src/business','src/database','app','models','config','tests','reports/figures','docs'
foreach ($folder in $folders) { if (!(Test-Path -LiteralPath $folder -PathType Container)) { throw "Dossier manquant $folder" } }
"$($folders.Count) dossiers vérifiés"
$packages = @('src','app') + @($folders | Where-Object { $_ -like 'src/*' })
foreach ($folder in $packages) { if (!(Test-Path -LiteralPath (Join-Path $folder '__init__.py') -PathType Leaf)) { throw "Paquet incomplet $folder" } }
"$($packages.Count) fichiers __init__.py vérifiés"
```

### Incidents et limites

Le bac à sable ne pouvait pas lancer le Python du profil Windows. La création de
`.venv`, l'installation et les tests ont donc été exécutés depuis le compte Windows
de Mohammed. Python global et les paramètres système sont restés inchangés.
Les requêtes CIM ont été refusées. Les mesures proviennent du registre Windows et de .NET.

Git refusait le dépôt créé par le compte du bac à sable. Le dossier `.git` du dépôt
encore vide a été recréé sous le compte de Mohammed en conservant son contenu.
La commande `git status` fonctionne sous ce compte sans exception globale.

Aucun blocage restant pour la phase 1. Les tests de données, d'entraînement,
d'accélération graphique et d'intégration restent à faire dans les phases concernées.

### Prochaine tâche

En phase 2, définir le schéma des historiques et des cibles avec une graine reproductible,
puis préparer le contrat d'intégration dans `docs/contrat.md`. Le scénario prévu couvre
5 000 clients sur six mois, avec une cible de résiliation au mois suivant pour chacun.
