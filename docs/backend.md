# Backend de rétention pour Streamlit

Le module [src/backend.py](../src/backend.py) regroupe les opérations de l'application
web. La phase 5 livre ces fonctions Python, sans écran, serveur HTTP ni appel à une API
payante. La [phase 6](phase6.md) les invoque directement depuis Streamlit.
Les fichiers de données, les poids et les résultats des phases 2 à 4 doivent être
présents sur la machine qui héberge le backend.

## Fonctions reliées aux écrans

Créer `api = open_backend()` une fois comme ressource de l'application. L'instance
conserve le modèle, la référence SHAP, la politique et le graphe compilé.
Les requêtes PostgreSQL ouvrent des connexions courtes. Aucun état de sélection
d'un utilisateur n'est stocké dans la ressource partagée.

| Fonction Python | Utilisation dans le navigateur |
| --- | --- |
| `api.dashboard()` | Effectifs clients et relevés, moyennes par mois, contrats, nombre de décisions, clients évalués dans le journal et actions |
| `api.search_customers(query="", limit=50, offset=0, contract=None)` | Recherche par identifiant complet ou partiel, filtre par contrat et pagination de 1 à 500 lignes. Chaque résultat indique `total_matches` |
| `api.get_customer("C01650")` | Fiche avec identifiant, dernier relevé `current` et liste `history`. Renvoie `None` pour un client absent |
| `api.get_history("C01650")` | Relevés chronologiques en unités brutes pour le tableau et les courbes |
| `api.predict("C01650")` | Score GRU, seuil, indicateur `at_risk`, référence et version |
| `api.explain("C01650")` | Score, référence SHAP, dix facteurs signés, matrice mensuelle et erreur de reconstruction |
| `api.offers()` | Version, priorité, intitulés et conditions du catalogue |
| `api.eligibility("C01650")` | Admissibilité de chaque offre, critères, valeurs observées et résultats détaillés |
| `api.recommend("C01650")` | Aperçu LangGraph sans écriture de décision |
| `api.recommend("C01650", request_id=token)` | Demande explicite d'enregistrement. Retourne la décision confirmée ou un état d'erreur |
| `api.decisions(customer_id=None, limit=50, offset=0, action=None)` | Journal PostgreSQL, du plus récent au plus ancien, filtrable par client et action |
| `api.get_decision(token)` | Détail d'une décision enregistrée, ou `None` |
| `api.performance()` | Métriques du test, paramètres retenus, 60 lignes d'apprentissage, chemins des figures et correspondance des versions |

Les lectures renvoient des dictionnaires et listes sérialisables. Les dates sont des chaînes ISO.
Les statistiques du journal portent sur les demandes enregistrées. Les performances du
test réservé restent distinctes. `model_performance()` est également accessible sans
connexion PostgreSQL. Les chemins des figures désignent des fichiers locaux du serveur,
à afficher directement depuis Streamlit.

## Fonctionnement sans terminal pour l'utilisateur final

L'application met `open_backend()` en cache, utilise les fonctions de lecture
à chaque changement de sélection et garde les résultats du client actif en session.
`portfolio()` et `model_info()` alimentent les indicateurs à partir du GRU chargé.
`recommendation_counts()` compte les propositions d'offre réellement enregistrées.
`recommend(..., on_step=...)` transmet les événements des nœuds exécutés par LangGraph.
Les calculs n'entraînent jamais le modèle. Un rafraîchissement ne doit pas créer de demande.

Pour l'enregistrement, créer le jeton une seule fois au moment de préparer l'action
explicite. Conserver le même jeton en session pour le double clic, la relance ou une
confirmation incertaine. Le renouveler pour une nouvelle demande volontaire ou un autre client.

```python
from src.backend import new_request_id, open_backend

api = open_backend()
preview = api.recommend("C01650")

# À l'initiative de l'utilisateur, avec un jeton conservé en session.
token = new_request_id()
result = api.recommend("C01650", request_id=token)
if result["recorded"]:
    saved = api.get_decision(token)
```

PostgreSQL impose une clé primaire UUID. Une nouvelle soumission du même jeton
pour le même client relit la décision d'origine, y compris après un redémarrage.
Un jeton déjà attribué à un autre client provoque une erreur. En cas de changement
de l'historique entre le calcul et l'écriture, le backend refuse la sauvegarde et
demande de recalculer. Un aperçu et une confirmation peuvent donc différer si le
dossier a changé entre les deux appels.

Si `recorded` vaut faux et que `error` est présent, afficher le message et ne jamais
annoncer un succès. Une panne pendant la validation peut laisser l'état du commit
incertain. Réutiliser le jeton pour vérifier. Les lectures seules peuvent lever
`psycopg.Error` lors d'une indisponibilité, `LookupError` pour un client absent ou
`ValueError` pour des données invalides. Prévoir un message générique et un bouton
de reconnexion pour la base. Garder les détails techniques et les secrets hors de l'écran.

## Choix commerciaux simulés

Le [catalogue](../config/offers.json) porte la version `retention-v1`. Les règles
utilisent uniquement les valeurs brutes au 30 juin 2026. La promotion couvre avril,
mai et juin. Le retard passé et le solde restant à payer sont deux informations distinctes.

- À partir de deux incidents en juin, un diagnostic technique gratuit est admissible.
  Cette offre est prioritaire si les deux offres sont admissibles.
- Une remise de 10 % pendant trois mois exige une ancienneté d'au moins douze mois,
  un solde impayé nul et aucune promotion récente. Les trois règles doivent passer.
- Un critère inconnu ne valide jamais une offre. Un historique incomplet ou une
  explication non vérifiée déclenche un contrôle humain sans offre.
- Le seuil du modèle vient de la validation. En dessous de 0,191673 environ, le
  graphe recommande un suivi sans offre, même si la personne est admissible.
  À partir du seuil exact, la première offre admissible est proposée. Sans offre
  possible, le graphe oriente vers un conseiller. Un client absent produit une
  décision distincte sans score.

Le [graphe](../src/agent/graph.py) récupère le client, valide son historique,
calcule le score, explique le résultat, évalue les règles et choisit une branche.
Les contributions SHAP décrivent le score. Elles ne remplacent aucune règle
commerciale. Le système recommande une action sans appliquer de remise ni envoyer
de message. Changer la version à chaque modification du catalogue et rouvrir le
backend pour charger les nouvelles règles.

## PostgreSQL local

En l'absence de `.env`, le projet génère un mot de passe et choisit un port libre
sur `127.0.0.1`. Les exécutables PostgreSQL 17.9 sont fournis par `pgembed` dans
`.venv`. Le cluster privé utilise l'authentification SCRAM et le schéma
`telecom` de la base `postgres`. Aucun service Windows ni paramètre système
n'est modifié. Le fichier `.env` et le dossier `.local` restent hors Git.
Conserver le fichier de connexion associé à la base. Les journaux techniques se
trouvent dans `.local/postgres.log`.

Pour une base existante, utiliser les champs de [.env.example](../.env.example)
dans le fichier privé `.env` avec le mode `external`. Conserver séparément la
configuration portable avant toute modification. L'instance externe doit être
locale, déjà démarrée et accessible avec les droits nécessaires à la création
du schéma et des tables. Le backend ne démarre ni n'arrête ce serveur.

Le [schéma SQL](../src/database/schema.sql) conserve clients, historiques,
offres par version et décisions. Le premier démarrage importe `history.csv`
si la table des clients est vide. Aucun résultat de juillet n'est importé.
La commande d'import explicite peut ajouter les lignes manquantes. Les clés
existantes sont préservées. Une divergence de catalogue sous la même version
est refusée. Le journal conserve aussi les identifiants demandés mais absents.

Commandes de maintenance du développeur dans PowerShell, indépendantes de la navigation web.

```powershell
.\.venv\Scripts\python.exe -m src.database.setup
.\.venv\Scripts\python.exe -m pytest -q tests/test_agent.py tests/test_postgres.py -W error
.\.venv\Scripts\python.exe -m src.database.local
```

La dernière commande arrête uniquement le serveur portable du projet. Les données
persistent. Le prochain appel à `open_backend()` le redémarre. Les tests d'intégration
utilisent un autre cluster temporaire et ne modifient pas le journal de démonstration.
