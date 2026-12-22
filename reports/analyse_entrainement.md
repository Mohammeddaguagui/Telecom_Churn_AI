# Usages avant la résiliation de juillet 2026

Analyse limitée aux 3500 clients synthétiques de l'entraînement (21000 relevés de janvier à juin). Chaque client compte une seule fois dans la répartition des classes.

## Déséquilibre des classes

| Situation en juillet | Clients | Part |
| --- | ---: | ---: |
| Résiliation | 629 | 17,97 % |
| Maintien | 2871 | 82,03 % |

On compte environ 4,6 maintiens pour un départ. Prédire systématiquement le maintien manquerait tous les départs.

## Évolution des moyennes mensuelles

![Usages moyens par groupe de janvier à juin](figures/usages.png)

| Groupe défini en juillet | Mesure | Janvier | Juin | Variation relative |
| --- | --- | ---: | ---: | ---: |
| Résiliation | Internet (Go) | 40,43 | 29,77 | -26,4 % |
| Résiliation | Appels (min) | 275,54 | 237,98 | -13,6 % |
| Maintien | Internet (Go) | 40,14 | 40,31 | 0,4 % |
| Maintien | Appels (min) | 267,79 | 271,51 | 1,4 % |

Les groupes sont définis après observation de la cible, uniquement pour cette analyse. Le simulateur augmente la probabilité de résiliation lorsque l'usage Internet baisse. Cette association est donc en partie construite et ne prouve aucune causalité.

## Les six relevés du client fictif C00001

Exemple choisi par ordre d'identifiant dans l'entraînement. La dernière colonne indique une promotion dans les trois derniers mois.

| Fin du mois | Go | Appels (min) | Tarif (MAD) | Ancienneté (mois) | Contrat | Réclamations | Incidents | Retard (j) | Impayé (MAD) | Promo |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 2026-01-31 | 29,48 | 277 | 199 | 3 | monthly | 0 | 1 | 0 | 0,00 | 1 |
| 2026-02-28 | 38,85 | 152 | 199 | 4 | monthly | 0 | 2 | 9 | 0,00 | 1 |
| 2026-03-31 | 47,74 | 219 | 199 | 5 | monthly | 1 | 0 | 0 | 0,00 | 1 |
| 2026-04-30 | 46,87 | 253 | 199 | 6 | monthly | 0 | 1 | 0 | 0,00 | 0 |
| 2026-05-31 | 45,09 | 213 | 199 | 7 | monthly | 0 | 1 | 0 | 0,00 | 0 |
| 2026-06-30 | 37,81 | 183 | 199 | 8 | monthly | 0 | 0 | 4 | 120,77 | 0 |
