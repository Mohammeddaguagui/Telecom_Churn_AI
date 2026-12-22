# Telecom Retention AI · Guide de l'application

## Accès local

Sur le poste du projet, double-cliquer sur `lancer_application.bat`. Le lanceur vérifie
l'environnement et les fichiers indispensables, attend que Streamlit réponde sur
[127.0.0.1:8501](http://127.0.0.1:8501), puis ouvre le navigateur. Conserver la fenêtre
de lancement. Ctrl+C dans cette fenêtre arrête le serveur web lancé par le fichier.
Si une instance Streamlit occupe déjà ce port, le lanceur ouvre son adresse.
L'accès reste limité au poste local. La première lecture, notamment le calcul de SHAP,
peut prendre quelques secondes.

## Utilisation

| Page | Opérations |
| --- | --- |
| Tableau de bord | Filtrer par contrat ou impayé, comparer Internet et appels, consulter les dix risques les plus élevés et ouvrir un client. |
| Portefeuille clients | Saisir un identifiant complet ou partiel et valider avec Entrée. Trier par colonne, sélectionner une ligne puis consulter les relevés et la fiche. |
| Analyse prédictive | Le dossier sélectionné est analysé à l'ouverture. Le bouton de prédiction relance le calcul. Consulter le score, les usages et les contributions SHAP. |
| Agent de rétention | Examiner les conditions puis lancer explicitement l'agent pour calculer et enregistrer la décision. Les étapes affichées proviennent des événements LangGraph. |
| Historique des décisions | Filtrer par client, période inclusive en heure de Casablanca et action. Cliquer sur une ligne pour lire les justificatifs sauvegardés. Le CSV exporte les lignes filtrées avec leur identifiant complet. |
| Performances IA | Examiner le test réservé, les courbes, les erreurs au seuil choisi, la perte, l'architecture et les limites du GRU. |

## Lecture des résultats

- Les historiques synthétiques de janvier à juin 2026 sont les seules observations client
  utilisées à l'inférence. La cible de juillet sert à l'évaluation. Elle ne figure pas dans
  les entrées du réseau. Aucun apprentissage n'a lieu sur le site.
- Sur les 5 000 clients évalués lors du contrôle, 1 936 atteignent le seuil du modèle.
  Le risque moyen prédit est de 20,74 %. Ces chiffres décrivent le portefeuille complet,
  entraînement et validation inclus. Ils ne mesurent pas la qualité du modèle.
- Le niveau élevé commence au seuil choisi sur validation (19,17 % après arrondi).
  Le repère de 10 % dans `app/services.py` sépare faible et modéré uniquement pour
  l'affichage. Il ne change aucune décision et n'a aucun lien avec le Recall@10%.
- Le compteur des recommandations cumule les **propositions d'offre enregistrées**
  pour la sélection. Les suivis simples et contrôles humains figurent dans l'historique.
- Le score du GRU est une estimation. Une hausse de 5 points SHAP ajoute 0,05 à
  la probabilité de référence. Les contributions signées sont agrégées sur les six mois.
  Elles décrivent le calcul du modèle. Elles ne prouvent ni causalité ni efficacité d'une offre.
- Les courbes ROC et précision-rappel sont reconstruites à partir des scores conservés
  et des étiquettes du test après vérification des identifiants, de l'empreinte et
  des métriques. Aucune importance SHAP globale n'est affichée.

## Enregistrement et contrôles

Le modèle et le graphe sont réutilisés. Les scores par lots de 512 sont mis en cache
pendant cinq minutes au plus, avec la version du modèle et l'état des fichiers.
Le menu **Filtres** du tableau de bord permet d'actualiser les données immédiatement.
SHAP est calculé pour un dossier à la fois. Une séquence invalide reste sans score.
L'agent relit les données et vérifie que l'historique n'a pas changé avant l'écriture
d'une décision avec score.

Chaque demande explicite reçoit un identifiant unique conservé en session. En cas
d'échec, utiliser **Réessayer la demande** pour conserver le même identifiant. Après
confirmation, **Nouvelle demande** réarme le bouton sans écrire. PostgreSQL interdit
deux enregistrements pour le même identifiant. Actualiser le navigateur réinitialise
la session sans lancer l'agent. En cas de doute après une coupure, consulter le journal
avant de faire une nouvelle demande. Aucune action n'envoie une offre au client.

| Dossier du jeu actuel | Comportement observé |
| --- | --- |
| C01650 | Diagnostic technique admissible, remise refusée en raison du solde impayé. |
| C02789 | Remise admissible. |
| C00207 | Risque de 83,02 %, deux offres refusées, intervention humaine. |
| C00008 | Risque sous le seuil, suivi simple. |

## Reproduire les vérifications

Dans PowerShell, depuis le dossier du projet, utiliser les commandes suivantes.

```powershell
Set-Location -LiteralPath 'C:\AI-Projects\Telecom_Churn_AI'
.\lancer_application.bat --check
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q -W error
```

Le scénario AppTest de `tests/test_postgres.py` utilise une base temporaire réelle.
Les deux pannes de service de `tests/test_app.py` sont simulées. Pour contrôler aussi
le rendu, laisser l'application ouverte et utiliser Chrome installé sur le poste.
L'outil de test facultatif Playwright est isolé dans `.local`. Dans un autre terminal
PowerShell à la racine, exécuter la première ligne uniquement si l'outil est absent.

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: --target .local\test-browser playwright==1.66.0
$env:PYTHONPATH = (Resolve-Path .local\test-browser).Path
.\.venv\Scripts\python.exe tests\browser_check.py --width 1366
```

Ce contrôle parcourt les six écrans dans Chrome sans fenêtre, vérifie la recherche et
l'affichage des offres refusées, puis le téléchargement CSV si le journal contient des
décisions. Les vues sont conservées sous `.local/verification` hors Git. Il ne déclenche
aucune recommandation dans la base de démonstration.

Pour la vérification sur le poste de présentation, contrôler le zoom et la lisibilité
des textes, la sélection d'une ligne triée, les infobulles, l'ouverture du CSV dans
le tableur utilisé et l'ouverture automatique du navigateur par double-clic.

Si un prérequis manque, suivre le [README](../README.md). Conserver ensemble la base
locale et son fichier privé `.env`. En cas de panne de PostgreSQL, vérifier le service
puis utiliser **Réessayer**. Les résultats expérimentaux restent consultables à partir
des rapports locaux lorsque ceux-ci sont disponibles.
