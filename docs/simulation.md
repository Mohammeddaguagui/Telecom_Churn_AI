# Simulation et préparation des données

## Une cohorte observée pendant six mois

Le simulateur crée 5 000 clients actifs de janvier à juin 2026. Chaque fin de mois
produit un relevé. On cherche ensuite à savoir si le client résilie pendant juillet.
La graine 42 fixe les tirages. Le [contrat](contrat.md) précise les champs, leurs unités
et les bornes vérifiées.

Les choix suivants sont des hypothèses pédagogiques de simulation, sans calibration
sur des données d'opérateur.

- Trois profils de consommation partent de forfaits à 99, 199 ou 349 MAD.
  Une hausse de 20 ou 40 MAD peut survenir à partir de mars. Le contrat reste
  stable et l'ancienneté augmente d'un mois à chaque relevé.
- Une tendance individuelle donne un usage décroissant, stable ou croissant.
  Le volume Internet et la durée des appels suivent cette tendance commune,
  avec des fluctuations mensuelles distinctes. Les incidents réduisent le volume
  Internet et augmentent la fréquence simulée des réclamations.
- La propension au retard varie selon le client. Une facture payée tard peut déjà
  être soldée en fin de mois. Le solde porte uniquement sur la facture du mois,
  sans cumul de dette. Par exemple, dans l'entraînement, C00001 a 9 jours de retard
  et 0 MAD d'impayé en février, puis 4 jours de retard et 120,77 MAD d'impayé en juin.
- L'indicateur de promotion couvre le mois observé et les deux précédents.
  Les événements de novembre et décembre 2025 sont simulés uniquement pour initialiser
  cette fenêtre. Aucun événement futur n'entre dans le calcul.

## Tirage de la résiliation

Le [simulateur](../src/data/simulate.py) compare l'usage moyen de mai et juin
à celui de janvier et février. Une baisse relative augmente le risque. Les plaintes,
incidents et retards d'avril à juin, le contrat mensuel, une ancienneté inférieure
à 12 mois, la hausse du tarif et un impayé fin juin l'augmentent également.
Une promotion récente le diminue par hypothèse.

Le simulateur additionne ces effets pondérés et un bruit gaussien d'écart type 0,6.
La sigmoïde transforme cette somme en une probabilité entre 0 et 1. Un tirage de
Bernoulli fournit la cible. Deux situations semblables peuvent donc conduire à des
résultats différents. Les profils latents, le bruit, la pente, le risque calculé et
la probabilité interne ne sont jamais exportés comme variables du modèle.

## Contrôles et prévention des fuites

1. Vérifier les colonnes, l'unicité des couples client-mois, les six dates exactes,
   les valeurs manquantes, les bornes, la progression de l'ancienneté, le solde,
   la couverture des cibles et leur caractère binaire.
2. Trier puis mélanger les identifiants avec la graine 42, sans consulter les cibles.
   Attribuer 3 500 clients à l'entraînement, 750 à la validation et 750 au test.
   Le rapport descriptif utilise uniquement les 3 500 premiers clients du tirage.
3. Ajuster le prétraitement sur les 21 000 relevés d'entraînement. Les neuf colonnes
   numériques utilisent la médiane pour l'imputation puis un centrage et une réduction
   par colonne. Le contrat utilise la modalité la plus fréquente puis trois indicateurs
   binaires. Un contrat inconnu déclenche une erreur. Les données simulées complètes
   n'ont pas nécessité de remplacement. Un test séparé vérifie l'imputation.
4. Appliquer les mêmes transformations à chaque ensemble. Les identifiants et dates
   servent uniquement à regrouper et ordonner. Aligner les cibles grâce à l'identifiant.
   Conserver les six mois dans l'ordre, avec douze valeurs par mois.
5. Réserver la validation au choix des paramètres du GRU et le test à l'évaluation
   finale. Les contrôles structurels des fichiers ne mesurent aucune performance.

## Limites

Ces simulations illustrent les mécanismes choisis dans le code. Elles ne mesurent
ni le taux de départ d'un opérateur réel ni l'effet commercial d'une remise.
Tous les clients ont un historique complet sur une même période. La séparation par
client ne permet pas de vérifier la généralisation à une autre année. Une évaluation
réelle demanderait notamment des données indépendantes sur une période ultérieure
et une étude de l'effet des offres.
