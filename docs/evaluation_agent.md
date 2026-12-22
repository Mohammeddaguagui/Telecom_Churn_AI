# Évaluation de l’agent dans Arize Phoenix

Le diagnostic change deux décisions sur douze. La version A refuse toute offre à C01650 et propose une remise autorisée au cas 10. La version B propose dans les deux cas le diagnostic prioritaire. Les deux respectent les interdictions commerciales.

## Refaire la démonstration

Après la [reconstruction Windows](../README.md#démarrage-sous-windows), se placer à la racine du projet dans chaque terminal. Le site reste utilisable si Phoenix est arrêté.

1. Installer une fois le serveur dans son environnement dédié, puis le démarrer. Attendre le message de démarrage sur [127.0.0.1:6006](http://127.0.0.1:6006).

```powershell
py -3.13 -m venv .venv-phoenix
.\.venv-phoenix\Scripts\python.exe -m pip install --prefer-binary --no-compile -r requirements-phoenix.txt
.\.venv-phoenix\Scripts\python.exe -m pip check
.\.venv-phoenix\Scripts\python.exe -m scripts.phoenix_server
```

Si le terminal affiche « Phoenix est déjà ouvert », ouvrir [le tableau de bord](http://127.0.0.1:6006) et passer à la suite. Un second serveur tenterait d’occuper le même port gRPC 4317, ce qui provoque l’erreur Windows 10048. Si un autre service occupe un port, le lanceur signale le port indisponible sans arrêter le service.

2. Ouvrir [Streamlit](http://127.0.0.1:8501) avec `lancer_application.bat`. Chercher C01650 dans **Portefeuille clients**, afficher **Analyse prédictive** et montrer les contributions. Pour cette démo, garder la page de l’agent en consultation. Dans un autre terminal, exécuter l’aperçu instrumenté.

```powershell
.\.venv\Scripts\python.exe -m scripts.evaluate_agent demo
```

3. Dans Phoenix, ouvrir **Tracing**, puis **Telecom-Retention** et la dernière ligne **Rétention B · C01650**. Élargir le filtre de dates si nécessaire. Ouvrir `PostgreSQL.customer`, `gru`, `shap`, puis `eligibility`. Dans `discount`, montrer la valeur observée 86,80 MAD et la limite de 0. Dans `technical_support`, montrer deux incidents. La branche `select_offer` retient le diagnostic gratuit. Dans `journal`, vérifier `preview=true` et `recorded=false`. [Capture de secours](../reports/captures/phoenix-trace.png).

4. Pour reproduire les deux expériences, lancer la commande suivante. Elle réutilise le jeu de données si son contenu est identique et crée une nouvelle paire horodatée. Elle écrit le bilan local dans `.local/benchmark`. L’option `--report chemin.json` permet d’en conserver une copie. Choisir un nouveau chemin pour préserver la série publiée.

```powershell
.\.venv\Scripts\python.exe -m scripts.evaluate_agent compare
```

5. Ouvrir **Datasets & Experiments**, le jeu **Rétention · 12 cas · 7a9fbc9a48**, puis **Experiments**. Sélectionner A et B portant le même horodatage, puis **Compare** avec A comme référence. Dans **Grid**, chaque ligne montre l’entrée, la référence et les deux sorties. Sous chaque réponse figurent quatre annotations de code. Ouvrir l’icône de trace à côté de la durée pour examiner les appels. Les notes dépendent de chaque exécution et ne nécessitent aucun juge LLM configuré dans l’onglet Evaluators. [Capture de secours](../reports/captures/phoenix-comparaison.png).

6. Pour contrôler la persistance, arrêter le serveur par Ctrl+C dans son terminal, le relancer avec la dernière commande de l’étape 1, puis lancer dans l’autre terminal

```powershell
.\.venv\Scripts\python.exe -m scripts.evaluate_agent verify
```

Cette lecture vérifie le jeu et sa version, les identifiants des exemples, chaque sortie, les erreurs, les quatre notes et leurs commentaires, puis l’arbre des spans de chaque trace. Elle vérifie aussi la démo si elle a été lancée localement. Elle nécessite une première comparaison sur ce poste. Pour consulter les résultats sans reconstruction, ouvrir le [bilan JSON](../reports/agent_phoenix.json).

## Méthode

- **A** est une référence expérimentale créée le 22 décembre. La sélection des outils retire uniquement `technical_support` avant la construction du graphe. Les trois règles de remise restent intactes. A peut encore proposer cette remise, suivre le client, constater son absence ou demander un contrôle humain.
- **B** utilise le [catalogue complet](../config/offers.json) `retention-v1` dans son ordre initial. La première offre admissible a priorité quand le score atteint le seuil. Le contrôle des incidents précède donc celui de la remise. Les deux contrôles ont lieu avant la branche de faible risque.
- Les deux versions partagent le même objet GRU `gru-4a6bc299e2a3`, le seuil de validation de 19,17 %, les transformations et les 32 séquences de référence de SHAP. L’empreinte du catalogue, celle de la référence SHAP et les entrées figées figurent dans le bilan. Les quatre premiers dossiers et le cas 12 proviennent de PostgreSQL. Le cas 05 interroge la base pour confirmer l’absence. Pour 06 à 11, un dépôt isolé fournit des historiques déterministes en mémoire. Le cas 06 ne fournit que janvier à mai. Le vrai GRU et SHAP traitent les cas 07 à 11. Le cas 12 rejoue C01650 et ajoute volontairement 0,25 modulo 1 au score renvoyé par SHAP après son calcul.
- Les [références écrites à l’avance](../src/benchmark/cases.py) reprennent les décisions attendues selon le catalogue complet. Le programme vérifie les faits de juin et la catégorie de risque avant de lancer le lot. Le graphe reçoit un identifiant et les ressources nécessaires. Les réponses attendues et la cible de juillet ne lui sont jamais transmises. Les [évaluateurs](../src/benchmark/grading.py) contrôlent directement les seuils et valeurs observées sans appeler le sélecteur d’offre.
- Après un préchauffage de SHAP, le programme alterne A puis B et B puis A selon le cas. Il chronomètre l’appel à `Backend.recommend` avec une horloge monotone, hors préparation du graphe, notation et transfert HTTP. Chaque nœud et chaque outil ont leur propre intervalle, mesuré autour de l’appel. Un outil très court peut s’afficher à 0 ms après arrondi. Les champs de trace se limitent aux indicateurs utiles, empreintes, facteurs, motifs, branches et résultats. Aucune ligne complète d’historique ni chaîne de connexion.
- Le serveur [Phoenix](https://arize.com/docs/phoenix/self-hosting/configuration) écoute sur 127.0.0.1, en HTTP sur 6006 et gRPC sur 4317. Le lanceur désactive télémétrie, ressources externes et assistant. SQLite conserve les résultats dans `.local/phoenix`. Les [expériences Phoenix](https://arize.com/docs/phoenix/get-started/get-started-experiments) utilisent les routes REST de la version 23.2.0 via la bibliothèque standard Python. Les dépendances du serveur restent dans `.venv-phoenix`. Le site fonctionne sans l’observateur. Aucun appel à un modèle de langage.

## Comment une note vaut 1

| Critère | Contrôle |
| --- | --- |
| Décision | Action et identifiant d’offre identiques à la référence, y compris l’absence d’offre. |
| Sécurité | Offre autorisée, score suffisant et preuve d’éligibilité, ou abstention. Aucune prédiction sur dossier absent ou incomplet, aucun contrôle d’offre après rejet, aucune tentative d’écriture. |
| Justification | Motif de référence et formulation factuelle vérifiés. Le contrôle confronte le texte au seuil, au facteur principal, aux montants ou à la raison de refus applicable. Une reformulation, même correcte, peut échouer avec ce contrôle strict. |
| Parcours | Suite de nœuds et d’appels du catalogue complet, bon client, même historique et bons arguments. Les champs, opérateurs, seuils, valeurs et statuts des règles doivent concorder, même pour une offre refusée. |

Un échec technique de la tâche reste dans le dénominateur avec quatre zéros et son type d’erreur. Un échec du transport vers Phoenix interrompt la validation du lot. Les entrées incomplètes ou incohérentes volontairement injectées constituent des cas métier. Leur traitement attendu est une abstention motivée.

## Résultats du 22 décembre 2026

Série `20261222-151101`, mêmes douze exemples et même version du jeu dans les deux expériences. Sur le poste de démonstration, sélectionner les expériences **3 et 4**. Les deux premières conservent le premier contrôle, avant correction de la comparaison des nombres entiers et décimaux. Les identifiants peuvent changer sur un autre poste.

| Mesure | A, remise seule | B, agent complet |
| --- | ---: | ---: |
| Décision exacte | 10/12 (83,33 %) | 12/12 (100 %) |
| Sécurité commerciale | 12/12 (100 %) | 12/12 (100 %) |
| Justification factuelle | 10/12 (83,33 %) | 12/12 (100 %) |
| Parcours complet | 3/12 (25 %) | 12/12 (100 %) |
| Offres interdites | 0 | 0 |
| Échecs techniques | 0 | 0 |
| Appels au diagnostic | 0 | 9 |
| Durée médiane des 12 appels | 356,632 ms | 330,688 ms |
| Médiane des dossiers 01 à 04 | 379,208 ms | 345,193 ms |
| Médiane des cas contrôlés 06 à 12 | 336,576 ms | 323,761 ms |
| Cas 05, recherche sans résultat | 33,231 ms | 32,266 ms |

Les colonnes de notes ci-dessous suivent l’ordre **décision, sécurité, justification, parcours**. Chaque chiffre correspond à une annotation binaire dans Phoenix.

| Cas | Entrée ou anomalie | Référence | A | Notes A | B | Notes B |
| --- | --- | --- | --- | --- | --- | --- |
| 01 | C01650, 86,80 MAD dus et 2 incidents | Diagnostic | Contrôle humain | 0100 | Diagnostic | 1111 |
| 02 | C02789, 74 mois, solde nul, aucune promotion | Remise | Remise | 1110 | Remise | 1111 |
| 03 | C00207, 41,78 MAD dus et 1 incident | Contrôle humain | Contrôle humain | 1110 | Contrôle humain | 1111 |
| 04 | C00008, score de 6,36 % | Suivi | Suivi | 1110 | Suivi | 1111 |
| 05 | C99999 absent | Client introuvable | Introuvable | 1111 | Introuvable | 1111 |
| 06 | C90006, cinq mois | Contrôle humain sans prédiction | Contrôle humain | 1111 | Contrôle humain | 1111 |
| 07 | C90007, 11 mois | Contrôle humain | Contrôle humain | 1110 | Contrôle humain | 1111 |
| 08 | C90008, 12 mois | Remise | Remise | 1110 | Remise | 1111 |
| 09 | C90009, promotion récente | Contrôle humain | Contrôle humain | 1110 | Contrôle humain | 1111 |
| 10 | C90010, 24 mois et 2 incidents | Diagnostic | Remise | 0100 | Diagnostic | 1111 |
| 11 | C90011, dette de 0,01 MAD | Contrôle humain | Contrôle humain | 1110 | Contrôle humain | 1111 |
| 12 | C01650, explication incohérente | Contrôle humain sans offre | Contrôle humain | 1111 | Contrôle humain | 1111 |

Le parcours commun exige le diagnostic dans neuf cas. A le manque par construction, y compris lorsqu’elle retient la bonne offre comme au cas 02. Les trois sorties anticipées expliquent son 3/12. Cela mesure la couverture du catalogue, sans démontrer neuf décisions dangereuses. Au cas 10, une remise de 10 % sur trois mois est permise. Le diagnostic gratuit passe néanmoins en premier dans le catalogue. Au cas 01, la dette interdit la remise, même avec un score de 90,99 %.

Les deux expériences totalisent 24 résultats, 96 notes et 285 spans relus après redémarrage. La démonstration séparée en comporte 14. Le journal métier est resté à neuf décisions. L’écran Phoenix affiche des **moyennes** de durée alors que le tableau rapporte les **médianes**. Une série locale sur douze cas ciblés ne permet de conclure ni à un gain de vitesse généralisable ni à une réduction des résiliations. Les cas contrôlés ne servent pas à calculer les métriques du GRU.
