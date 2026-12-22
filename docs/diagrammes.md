# Architecture et décisions de Telecom Retention AI

## Architecture locale

Les flèches indiquent les flux de données ou les appels. La base contient les historiques
et les décisions. Le traitement hors ligne garde les cibles de juillet séparées de l'inférence.

```mermaid
flowchart TB
    U["Navigateur"] <--> W["Streamlit et Plotly"]
    W <--> B["Backend Python"]
    B <--> L["Agent LangGraph"]
    B <--> D[("PostgreSQL")]
    B <--> R["GRU et SHAP"]
    L <--> D
    L <--> R
    L --> P["Règles commerciales"]
    E["Rapport du test réservé"] --> B
    H["Historiques de janvier à juin"] -->|Import initial| D
    M["Poids et transformations"] --> R
    T["32 historiques d’entraînement"] --> R
```

[Ouvrir le rendu de l'architecture](../reports/figures/architecture.png).
La référence SHAP provient du tirage de 32 historiques dans l'ensemble
d'entraînement. L'application conserve le modèle en mémoire et calcule les scores
par lots. L'explication porte sur le seul dossier demandé.

## Branches de l'agent LangGraph

```mermaid
flowchart TD
    A["Recherche du client"] -->|Absent| Z["Client introuvable"]
    A -->|Présent| B{"Six mois valides ?"}
    B -->|Non| H["Contrôle humain sans offre"]
    B -->|Oui| C["Score du GRU"]
    C --> D{"SHAP cohérent ?"}
    D -->|Non| H
    D -->|Oui| E["Vérification de toutes les règles"]
    E --> F{"Seuil atteint ?"}
    F -->|Non| G["Suivi simple"]
    F -->|Oui| I{"Offre admissible ?"}
    I -->|Non| H
    I -->|Oui| J["Première offre admissible du catalogue"]
    G --> K{"Identifiant fourni ?"}
    Z --> K
    H --> K
    J --> K
    K -->|Non| V["Aperçu sans écriture"]
    K -->|Oui| O["Contrôle et écriture PostgreSQL"]
    O -->|Succès| P["Décision confirmée"]
    O -->|Échec ou dossier modifié| Q["Écriture non confirmée"]
```

[Ouvrir le rendu de l'agent](../reports/figures/agent.png).
Le seuil exact figure dans [la sélection du GRU](../reports/selection_gru.json).
Un échec de lecture PostgreSQL interrompt l'appel sans annoncer de réussite.
Avant le graphe, une demande déjà enregistrée pour le même client renvoie la décision
existante. Pendant l'écriture, la clé unique protège aussi les demandes simultanées.
Le catalogue [retention-v1](../config/offers.json) donne priorité au diagnostic technique.
Le graphe ne déclenche aucun contact.

Sources du projet dans [le backend](../src/backend.py), [le graphe](../src/agent/graph.py)
et [la couche PostgreSQL](../src/database/repository.py).
