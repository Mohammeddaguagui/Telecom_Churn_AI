# Captures de la démonstration

Le 22 décembre 2026, Chrome a affiché la [comparaison des deux versions](phoenix-comparaison.png)
et la [trace de C01650](phoenix-trace.png) après redémarrage du serveur Phoenix.
Les [instructions de démonstration](../../docs/evaluation_agent.md) permettent de les retrouver.

Les 11 images suivantes proviennent de Chrome le 16 décembre 2026. Streamlit a utilisé les
poids du projet et un PostgreSQL temporaire. Les identifiants clients sont synthétiques.
Le journal de cette session contient deux propositions d'offre et un contrôle humain.

| Vue | Observation à montrer |
| --- | --- |
| [Tableau de bord](tableau-de-bord.png) | Indicateurs du portefeuille après la démonstration |
| [Portefeuille](portefeuille.png) | Recherche de C02789 |
| [Analyse](analyse.png) | Score et consommation de C01650 |
| [SHAP](shap.png) | Contributions au score de C01650 |
| [Agent](agent.png) | Deux offres refusées pour C00207 |
| [Étapes](etapes.png) | Parcours exécuté pour C02789 |
| [Décision C02789](decision-C02789.png) | Remise de 10 % pendant trois mois |
| [Décision C01650](decision-C01650.png) | Remise refusée, diagnostic admissible |
| [Décision C00207](decision-C00207.png) | Contrôle humain |
| [Historique](historique.png) | Trois lignes après actualisation |
| [Performances IA](performances.png) | Classement sur le test réservé |

Pour recréer ces captures sur le poste équipé de Chrome, installer Playwright comme
dans le [guide de l'application](../../docs/phase6.md). Depuis la racine du projet, dans
PowerShell, lancer les commandes suivantes. Elles remplacent les images de cette galerie
par celles d'une nouvelle exécution, avec d'autres horodatages et identifiants de décision.

```powershell
$env:PYTHONPATH = (Resolve-Path .local\test-browser).Path
.\.venv\Scripts\python.exe -m scripts.capture_demo
```
