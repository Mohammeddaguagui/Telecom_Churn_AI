# Prédire la résiliation de juillet avec un GRU

Le GRU a classé **35 des 149 clients qui résilient** parmi les 75 scores les plus élevés.
Cela donne un rappel de **23,49 %** pour un budget de sélection de 10 % des clients.
Les 40 autres clients sélectionnés sont restés. Les 114 autres départs échappent à cette sélection.

Les observations et les départs sont synthétiques. La simulation favorise certaines
associations, notamment entre la baisse d'usage et la résiliation. Les résultats mesurent
la capacité du réseau à retrouver ces régularités chez d'autres clients de la même simulation.
Ils ne démontrent ni une performance chez un opérateur réel, ni l'effet commercial d'une offre.

## D'où viennent les scores ?

Le [simulateur](../src/data/simulate.py) produit les historiques et tire les réponses de juillet.
Le [GRU](../src/models/gru.py) reçoit uniquement les 12 variables préparées de janvier à juin,
dans l'ordre. Il ne reçoit ni identifiant, ni cible, ni probabilité interne du simulateur.

Au cours de [l'entraînement](../src/models/train.py), le réseau produit un nombre brut par
client, le logit. La fonction `BCEWithLogitsLoss` le compare à la cible connue du lot.
La rétropropagation calcule les gradients et Adam met à jour les poids. En prédiction,
la sigmoïde convertit le logit en score entre 0 et 1.

Pour le test, [predict.py](../src/models/predict.py) a enregistré les scores avant que
[evaluate.py](../src/evaluation/evaluate.py) ne lise les cibles pour les comparer. Le fichier
local `data/processed/test_scores.csv` contient les identifiants, scores et version du modèle.
Le fichier `data/processed/test_comparison.csv` y ajoute les réponses et les décisions de classement.
L'empreinte SHA-256 du premier est conservée dans [metrics_gru.json](metrics_gru.json).

### Quatre exemples vérifiés sur le test

| Client fictif | Score | Prédiction au seuil retenu | Résiliation simulée | Résultat |
| --- | ---: | --- | --- | --- |
| C01650 | 90,99 % | Oui | Oui | Vrai positif |
| C02789 | 73,23 % | Oui | Non | Faux positif |
| C00008 | 6,36 % | Non | Oui | Faux négatif |
| C00006 | 14,09 % | Non | Non | Vrai négatif |

Pour vérifier un exemple dans PowerShell sans réentraînement, lancer le calcul depuis
le seul historique. La deuxième commande affiche ensuite la réponse du simulateur.

```powershell
.\.venv\Scripts\python.exe -m src.models.predict --customer-id C00008
Import-Csv .\data\raw\targets.csv | Where-Object customer_id -eq 'C00008'
```

## Sélection sur validation

Les clients sont disjoints entre entraînement (3 500), validation (750) et test (750).
Le prétraitement a été ajusté sur l'entraînement. La graine vaut 42. Chaque candidat
comporte une couche GRU puis une couche linéaire. Les deux essais ont utilisé le CPU,
des lots de 128 clients, un taux d'apprentissage de 0,003 et 30 époques.

| Taille de l'état caché | Meilleure époque | Meilleure AP sur validation |
| ---: | ---: | ---: |
| 16 | 11 | 0,4512 |
| 32 | 7 | 0,4476 |

La meilleure précision moyenne (AP) sur validation détermine la taille et l'époque.
Le premier maximum est conservé en cas d'égalité. Le modèle retenu comporte 1 457 paramètres.
Sa perte d'entraînement passe de 0,5140 à la première époque à 0,3900 à la onzième.
Continuer à réduire la perte d'entraînement n'améliore pas systématiquement le classement
sur validation. Les poids de l'époque 11 ont été sauvegardés. Après rechargement, l'écart
maximal sur les 750 scores de validation est nul.

![Perte et classement sur validation](figures/entrainement_gru.png)

Le seuil de classification **0,191673** maximise le F1 de validation (0,4233).
Le F1 est la moyenne harmonique de la précision et du rappel. En cas d'égalité entre
plusieurs seuils, le plus élevé est retenu. Un score égal au seuil est classé positif.
Le seuil exact figure dans [selection_gru.json](selection_gru.json).
Les [60 lignes du journal](entrainement_gru.csv) permettent de comparer les époques.

## Évaluation finale

Les 750 clients réservés comprennent 149 résiliations et 601 maintiens, soit une
prévalence de 19,87 %. Aucun réglage n'a été choisi à partir du test.

| Mesure | Valeur | Interprétation |
| --- | ---: | --- |
| PR-AUC (AP) | 0,3947 | Précision moyenne pondérée par les gains de rappel |
| ROC-AUC | 0,7182 | Capacité à classer un départ au-dessus d'un maintien |
| Recall@10% | 23,49 % | 35 départs retrouvés sur les 149 départs |
| Précision dans le top 10 % | 46,67 % | 35 départs parmi les 75 clients sélectionnés |

![Courbes précision-rappel et ROC du jeu réservé](figures/evaluation_gru.png)

La PR-AUC est calculée par paliers avec `average_precision_score` de scikit-learn.
On somme chaque précision multipliée par le gain de rappel correspondant, sans
interpolation trapézoïdale. La ROC-AUC est calculée avec `roc_auc_score`.

Le top 10 % utilise le classement par score décroissant, puis l'identifiant croissant
à score égal. La taille est arrondie au supérieur. Ici, le 75e score vaut 0,468798,
sans égalité à la frontière. Cette sélection de 75 clients est indépendante du seuil F1.

Au seuil F1 de validation, **301 clients** sont classés à risque. Parmi eux, 99 résilient
et 202 restent. Le tableau contient les 750 clients.

| Prédiction | Résiliation observée | Maintien observé |
| --- | ---: | ---: |
| Risque au moins égal au seuil | 99 | 202 |
| Risque inférieur au seuil | 50 | 399 |

### Cas limites

Si aucune résiliation n'est observée, le rappel et l'AP sont indéfinis.
La ROC-AUC est indéfinie dès qu'une classe manque. Ces valeurs sont consignées
comme `null` en JSON. Une entrée vide, des identifiants dupliqués, des cibles non
binaires ou des scores non finis ou hors de [0, 1] provoquent une erreur.
