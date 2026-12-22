# Pourquoi le GRU attribue-t-il ces scores ?

Le client fictif **C01650** reçoit un score de **90,99 %** pour juillet. Les trois
principales contributions à la hausse sont celles des réclamations, du solde impayé
et de l'usage Internet. Un autre client, **C02789**, reçoit un score de 73,23 %
et reste abonné. Dans les deux cas, SHAP explique le calcul du GRU. La raison
réelle d'une résiliation ou l'effet d'une offre ne peuvent pas en être déduits.

## Lire une explication

La référence de **20,66 %** est la moyenne des scores attribués par le GRU
à 32 clients tirés dans l'entraînement. Elle dépend de l'échantillon retenu.
Le taux de résiliation observé de l'entraînement (17,97 %) et le seuil
de classification (19,17 %) mesurent deux autres choses.

Chaque colonne ci-dessous représente un client. Les nombres signés sont des points
de pourcentage. Pour retrouver le score, ajouter les dix valeurs à la référence
commune avant d'arrondir.

![Contributions SHAP par variable pour les quatre clients](figures/contributions_shap.png)

### C01650, un calcul vérifiable

| Élément | Observation de janvier à juin | Points de pourcentage |
| --- | --- | ---: |
| Référence | Moyenne des scores des 32 historiques de référence | 20,66 |
| Réclamations | Une en avril et deux en juin | +18,23 |
| Impayés | Solde de 86,80 MAD fin juin | +15,13 |
| Internet | De 84,17 Go en janvier à 24,28 Go en juin | +9,97 |
| Sept autres variables | Somme signée de leurs contributions | +27,00 |
| **Score du GRU** | **Risque estimé de résiliation en juillet** | **90,99** |

La contribution des réclamations associe les six mois. Une contribution positive
en janvier est possible même avec zéro réclamation ce mois-ci. La comparaison
avec les historiques de référence et les interactions apprises déterminent le signe.

| Janvier | Février | Mars | Avril | Mai | Juin | Total |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| +0,34 | +0,04 | −0,07 | +4,54 | −0,49 | +13,87 | **+18,23** |

### Quand le modèle se trompe

Les quatre clients sont les exemples du [rapport d'évaluation](evaluation_gru.md).
Leurs cibles de juillet servent ici à commenter les erreurs après le calcul.

| Client | Score | Principal facteur en valeur absolue | Résultat au seuil de validation |
| --- | ---: | --- | --- |
| C01650 | 90,99 % | Réclamations (+18,23 points) | Résiliation détectée |
| C02789 | 73,23 % | Réclamations (+28,66 points) | Fausse alerte |
| C00008 | 6,36 % | Promotion récente (−3,91 points) | Résiliation manquée |
| C00006 | 14,09 % | Internet (−17,38 points) | Maintien correctement prévu |

Chez C00008, l'indicateur de promotion est actif d'avril à juin. Le GRU lui
associe une contribution négative et le client résilie malgré ce score faible.
Cela ne permet pas d'estimer ce qui se serait passé sans promotion.

## Méthode et vérification

1. Recharger le modèle `gru-4a6bc299e2a3` et le prétraitement ajusté en phase 2.
   L'explication utilise les historiques, sans lire les cibles ni réentraîner le réseau.
2. Sélectionner 32 historiques sans remise dans `train.npz` avec la graine 42.
   Aucun client de validation ou de test ne figure dans cet échantillon.
3. Regrouper les trois indicateurs de contrat avant le masquage. Les six mois
   de dix variables métier donnent 60 valeurs. À chaque évaluation, reconstituer
   les trois indicateurs exclusifs et les séquences de forme `(clients, 6, 12)`.
4. Avec SHAP 0.54.1, comparer le score après sigmoïde lorsque les valeurs du client
   remplacent progressivement celles des références. Le budget de 3 872 évaluations
   de masques correspond à 32 parcours aller-retour pour 60 positions variables.
5. Additionner les six contributions **avec leurs signes** pour chaque variable.
   Classer ensuite les dix sommes par valeur absolue. Conserver les dix valeurs
   pour la reconstruction, même si le terminal ne détaille que les trois premières.

L'écart absolu maximal entre le score du GRU et la référence augmentée des dix
contributions est de **2,97 × 10⁻⁸** en probabilité, sous la tolérance de 10⁻⁶.
Les scores recalculés individuellement concordent aussi avec ceux du lot de la phase 3
à cette tolérance. Ces contrôles vérifient la somme. Les contributions individuelles
restent des estimations sensibles aux références et aux permutations. Le masquage peut
combiner des mois ou des variables qui se rencontrent rarement ensemble en pratique.

Le fichier local `data/processed/shap_explanations.json` conserve les références,
les scores, les dix facteurs et les 60 contributions mensuelles par client.
Voir le [calcul SHAP](../src/explainability/shap_gru.py) et le
[contrat d'intégration](../docs/contrat.md).
