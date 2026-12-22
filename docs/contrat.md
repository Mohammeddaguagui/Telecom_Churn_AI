# Contrat d'intégration v1

Mohammed prépare les historiques, les séquences, le score et ses explications.
Le stockage, les contrôles commerciaux et le journal reprennent ces noms.
Saad peut utiliser les [fonctions du backend](backend.md) pour l'interface Streamlit.

## Historique mensuel

`data/raw/history.csv` contient une ligne par couple `(customer_id, month_end)`.
Les dates sont au format ISO `AAAA-MM-JJ`, les montants en dirhams marocains (MAD).
Les fichiers CSV utilisent UTF-8, la virgule comme séparateur et le point décimal.

| Champ | Type | Sens et limites incluses |
| --- | --- | --- |
| `customer_id` | chaîne | Identifiant fictif, lettre C et cinq chiffres |
| `month_end` | date | Dernier jour du mois, de janvier à juin 2026 |
| `internet_gb` | décimal | Volume mensuel de 0 à 500 Go |
| `call_minutes` | entier | Durée totale mensuelle de 0 à 3 000 minutes |
| `monthly_fee_mad` | décimal | Tarif mensuel de 50 à 1 000 MAD |
| `tenure_months` | entier | Ancienneté de 1 à 240 mois, augmente de 1 par mois |
| `complaints` | entier | Nombre de réclamations du mois, de 0 à 10 |
| `technical_incidents` | entier | Nombre d'incidents du mois, de 0 à 10 |
| `payment_delay_days` | entier | Jours de retard constatés sur la facture du mois, de 0 à 31 |
| `outstanding_mad` | décimal | Solde non réglé à la clôture, entre 0 et le tarif mensuel |
| `recent_promotion` | entier binaire | 1 si une promotion a été reçue ce mois-ci ou l'un des deux précédents |
| `contract_type` | chaîne | `monthly` (mensuel), `annual` (annuel) ou `two_year` (deux ans) |

Les six mois doivent être complets et uniques. Une facture réglée tardivement
peut avoir un retard positif et un solde nul. Pour une règle commerciale,
lire les valeurs brutes à la date de référence. Une information inconnue
ne permet jamais d'accepter une offre. Les valeurs imputées ou normalisées
servent uniquement au calcul du modèle.

## Cible isolée

`data/raw/targets.csv` contient une ligne par `customer_id` correspondant à l'historique.
`target_month` est une date de fin de mois (`2026-07-31`). L'entier `churn` vaut 1
si le client résilie en juillet et 0 sinon. Ni cette table ni les variables internes
de simulation ne doivent être fournies à l'agent lors d'une décision.

## Préparation et inférence

La date de référence de cette cohorte est le 30 juin 2026. Après contrôle par
`validate_history`, `make_sequences` accepte les six relevés bruts et le prétraitement
sauvegardé. Elle renvoie un tableau `float32` de forme `(nombre de clients, 6, 12)`
et les identifiants alignés. La liste `feature_names` dans `data/processed/metadata.json`
fait foi pour l'ordre des variables. Les trois indicateurs de contrat correspondent
à une seule variable métier lors de la restitution des contributions.

## Explications disponibles en phase 4

Créer une instance de `GRUExplainer` depuis `src.explainability.shap_gru` et appeler
`explain(history)` avec les six lignes brutes d'un seul client. Les colonnes attendues
sont celles de l'historique mensuel. Aucun champ de la table des cibles n'est requis.
La méthode vérifie l'historique et renvoie un dictionnaire réutilisable par l'agent.

| Champ | Type | Interprétation |
| --- | --- | --- |
| `customer_id`, `reference_date`, `model_version` | chaînes | Client, date ISO de fin d'historique et version des poids |
| `score`, `base_value` | nombres | Score après sigmoïde et moyenne des scores de référence |
| `factors` | liste de dix objets | Chaque objet contient `feature` et `contribution`, avec la somme signée sur les six mois, par amplitude décroissante |
| `monthly_contributions` | matrice de nombres | Six mois en lignes et dix variables en colonnes, dans l'ordre de `FEATURES` de `src/data/schema.py` |
| `additivity_error` | nombre | Écart absolu entre le score et la référence augmentée des dix contributions |

Une contribution de `0.08` s'affiche comme +8 points de pourcentage. Les signes
doivent être conservés. Pour ne montrer que les trois premiers facteurs, prendre
`factors[:3]`. La reconstruction complète utilise les dix. Une explication invalide
déclenche une erreur. Les facteurs ne déterminent pas l'éligibilité commerciale.

## Décision LangGraph et journal PostgreSQL

`api.recommend(customer_id)` calcule un aperçu. Avec `request_id`, le backend
recalcule et enregistre la décision ou relit la demande déjà enregistrée.
Une réponse en erreur comporte `error` et `recorded=False`. Dans ce cas,
certains champs peuvent être absents. Le journal contient les décisions confirmées.

| Champ | Type | Définition |
| --- | --- | --- |
| `customer_id` | chaîne | Identifiant demandé |
| `reference_date` | date | Fin du dernier mois connu |
| `request_id` | chaîne UUID ou null | Clé unique d'une demande explicite, nulle pour un aperçu |
| `recorded_at` | horodatage ISO 8601 ou null | Instant de journalisation avec fuseau, nul en aperçu |
| `model_version`, `policy_version` | chaînes | Versions du modèle et des règles utilisées |
| `score` | nombre entre 0 et 1 ou null | Probabilité de résiliation au mois suivant, null si non calculée |
| `threshold`, `base_value` | nombres | Seuil de validation et moyenne de référence SHAP, cette dernière peut être nulle si indisponible |
| `factors` | liste d'objets | `feature` (chaîne) et `contribution` (nombre signé, échelle de probabilité), agrégées sur les six mois |
| `evaluated_rules` | liste d'objets | `offer_id` et `rule_id` (chaînes), `observed` (valeur brute ou null), `status` parmi `passed`, `failed`, `unknown` |
| `offer_id` | chaîne ou null | Offre proposée, nulle si aucune offre |
| `action` | chaîne | `recommend_offer`, `monitor`, `human_review` ou `customer_not_found` |
| `reason` | chaîne | Motif utilisé par l'application, par exemple `no_eligible_offer` |
| `justification` | chaîne | Motif factuel compréhensible et vérifiable |

Les indicateurs `preview` et `recorded` sont deux booléens de la réponse de
`recommend`. Ils ne sont pas des colonnes du journal. Les facteurs affichés
peuvent être un sous-ensemble. Leur signe décrit l'influence
sur le score. L'éligibilité dépend des règles évaluées. Un résultat `failed` ou
`unknown` interdit l'offre concernée. Les listes restent vides si l'étape correspondante
n'a pas été exécutée.

### Extrait entièrement fictif

Ce message illustre le format d'une remise refusée. L'identifiant est hors de la
cohorte. Le score, les contributions, les règles et les versions sont inventés pour
l'exemple. Aucune décision n'a été enregistrée ni envoyée.

```json
{
  "customer_id": "C90001",
  "reference_date": "2026-06-30",
  "recorded_at": "2026-07-01T08:00:00Z",
  "model_version": "gru-exemple",
  "policy_version": "offres-exemple",
  "score": 0.72,
  "factors": [
    {"feature": "internet_gb", "contribution": 0.16},
    {"feature": "complaints", "contribution": 0.08}
  ],
  "evaluated_rules": [
    {"offer_id": "technical_support", "rule_id": "repeated_incidents", "observed": 0, "status": "failed"},
    {"offer_id": "discount", "rule_id": "tenure_at_least_12", "observed": 18, "status": "passed"},
    {"offer_id": "discount", "rule_id": "no_outstanding_mad", "observed": 70.0, "status": "failed"},
    {"offer_id": "discount", "rule_id": "no_recent_promotion", "observed": 0, "status": "passed"}
  ],
  "action": "human_review",
  "reason": "no_eligible_offer",
  "offer_id": null,
  "justification": "Remise refusée en raison d'un impayé de 70 MAD fin juin. Vérification humaine recommandée."
}
```
