# Soutenance de Telecom Retention AI

## Démonstration avec Phoenix du 22 décembre

Utiliser la [présentation de 18 diapositives](../output/presentation/Soutenance_Phoenix.pptx)
et le [parcours Streamlit et Phoenix](evaluation_agent.md). Montrer C01650,
ouvrir la trace de sa remise refusée, puis comparer le cas 10 et le cas 02.
Les diapositives 16 et 17 contiennent les captures de secours. Le protocole
reste en aperçu. Pour illustrer une écriture, utiliser uniquement le journal
de la session isolée déjà capturée, visible sur la diapositive 12.

Le scénario ci-dessous conserve le déroulé initial du 16 décembre. Il nécessite
une base de démonstration distincte pour les deux lancements avec écriture.

## Démonstration proposée en huit minutes

La durée et la répartition sont des suggestions pour le binôme. Utiliser les notes de
la [présentation](../output/presentation/Soutenance_Projet_4.pptx) pour la répétition.

### Avant de commencer

- Ouvrir [le site local](http://127.0.0.1:8501) avec `lancer_application.bat` et laisser la fenêtre du serveur ouverte.
- Ouvrir **Analyse prédictive** pour C01650 une première fois. Cela prépare SHAP sans créer de décision.
- Revenir au **Tableau de bord** et garder le [rapport](../output/pdf/Rapport_Telecom_Retention_AI.pdf)
  et les [captures](../reports/captures/README.md) à proximité. Vérifier le zoom sur le vidéoprojecteur.
- Noter l'effectif du journal. La démonstration avec deux lancements de l'agent ajoute deux décisions.
  Les anciens essais restent visibles. Les captures utilisent une autre base, créée pour la vérification.

| Temps | Intervenant proposé | Support et action |
| --- | --- | --- |
| 0 à 1 min | Mohammed puis Saad | Diapositives 1 et 2. Poser la question du risque et distinguer les 5 000 clients du test réservé. |
| 1 à 2 min 30 | Mohammed | Diapositives 3 et 4. Suivre les courbes de consommation, présenter les 12 entrées et la séparation par client. |
| 2 min 30 à 3 min 30 | Mohammed | Diapositive 5 et page **Performances IA**. Expliquer les deux dénominateurs du rappel et de la précision. |
| 3 min 30 à 4 min 30 | Mohammed | Diapositive 6 et analyse de C01650. Lire deux contributions SHAP. |
| 4 min 30 à 6 min 30 | Saad | Diapositives 7 à 9. Exécuter les deux parcours ci-dessous. |
| 6 min 30 à 7 min 15 | Saad | Diapositive 10. Vérifier la persistance et l'absence de doublon dans PostgreSQL. |
| 7 min 15 à 8 min | Mohammed | Diapositive 11. Discuter les limites de la simulation et l'expérience nécessaire pour mesurer les départs évités. |

**Ouverture possible.** « Un client présente 90,99 % de risque de départ. Peut-on lui offrir une remise ? Nous allons montrer comment le modèle produit le score, puis pourquoi l'agent peut refuser cette remise. »

### Parcours A. Une remise admissible

1. Dans **Portefeuille clients**, saisir `C02789` puis Entrée. Montrer 74 mois d'ancienneté et un solde nul.
2. Choisir **Analyser ce client**. La consommation Internet passe de 47,72 à 15,94 Go. Le GRU donne 73,23 %.
3. Choisir **Obtenir une stratégie de rétention**. Lire les trois conditions de la remise. La promotion récente vaut zéro et aucun incident ne justifie un diagnostic.
4. Cliquer une seule fois sur **Lancer l'agent de rétention**. Attendre la confirmation et présenter [la recommandation](../reports/captures/decision-C02789.png) de 10 % pendant trois mois. Aucun message ne part vers le client.
5. Préciser que C02789 reste abonné dans le tirage de juillet. Cette fausse alerte empêche d'attribuer le maintien à une offre.

### Parcours B. Une remise refusée malgré un risque supérieur

1. Sélectionner `C01650` dans **Analyse prédictive**. Le score atteint 90,99 %. Les réclamations ajoutent 18,23 points et les impayés 15,13 points.
2. Ouvrir l'agent. Deux incidents en juin satisfont la règle du diagnostic. Le solde de 86,80 MAD bloque la remise.
3. Lancer l'agent et montrer [la décision justifiée](../reports/captures/decision-C01650.png). Si une demande antérieure apparaît dans la même session, utiliser **Nouvelle demande** uniquement pour créer volontairement une autre décision.
4. Dans **Historique des décisions**, filtrer par client et date, ouvrir la ligne et relever son identifiant. Actualiser le navigateur, revenir au journal et comparer le même identifiant et le nombre de lignes.
5. Si le temps le permet, consulter `C00207`. Un incident et un impayé de 41,78 MAD excluent les deux offres. Montrer le [recours humain](../reports/captures/decision-C00207.png) sans refaire une écriture.

**Conclusion possible.** « Les 75 premières alertes contiennent 35 départs. Pour savoir combien de départs une remise évite, il faudrait comparer deux groupes admissibles répartis au hasard entre remise et suivi habituel. »

### En cas d'incident

En l'absence de confirmation, relire le journal avant de créer une nouvelle demande.
Utiliser **Réessayer la demande** si le bouton reste disponible. En cas de panne persistante,
montrer les captures datées de la session de vérification et préciser qu'il s'agit d'une
exécution antérieure. Le rapport contient les métriques et les explications utiles hors ligne.

## Questions probables du jury

### Données et apprentissage

**1. Où sont les observations et les réponses ?**  
`data/raw/history.csv` contient les six mois de relevés. `data/raw/targets.csv` contient le résultat de juillet. Le simulateur les génère séparément.

**2. Avez-vous programmé les réponses du GRU ?**  
Le simulateur fixe des associations puis tire des cibles avec du bruit. Le réseau apprend ses poids sur 3 500 clients. À l'inférence il reçoit seulement les variables historiques du client étudié, sans cible ni probabilité interne du simulateur. C00008 illustre une erreur réelle du modèle.

**3. Comment le démontrer ?**  
Le contrôle `scripts/verify_delivery.py` reconstruit les entrées depuis les relevés du test. Il calcule les 750 scores avant d'ouvrir les étiquettes et vérifie l'empreinte des scores archivés. L'écart maximal observé est nul.

**4. Pourquoi un GRU ?**  
Il lit les six mois dans l'ordre et ses portes règlent ce qu'il conserve de son état précédent. C'est un modèle compact pour ce projet. Aucune comparaison ne prouve sa supériorité sur un Transformer ou une régression logistique.

**5. Pourquoi 12 variables alors que SHAP en montre 10 ?**  
Le contrat devient trois indicateurs binaires qui s'ajoutent aux neuf variables numériques. SHAP regroupe les modalités du contrat pour éviter des combinaisons impossibles.

**6. Comment empêchez-vous la fuite de données ?**  
Un client appartient à un seul ensemble. Le prétraitement s'ajuste sur l'entraînement. L'identifiant, les dates et la réponse future restent hors des entrées.

**7. Pourquoi 11 époques alors que la courbe en montre 30 ?**  
Chaque candidat effectue 30 époques. La meilleure précision moyenne sur validation survient à l'époque 11 pour les 16 unités. Nous rechargeons ces poids.

### Mesure du risque

**8. Pourquoi le seuil vaut-il 19,17 % ?**  
Il maximise le F1 sur validation. Le repère visuel de 10 % distingue faible et modéré. Le classement des 10 % les plus risqués suit encore une autre règle.

**9. Quelle différence entre rappel et précision ?**  
Les 35 départs retenus représentent 35/149 des départs, soit 23,49 % de rappel, et 35/75 des dossiers sélectionnés, soit 46,67 % de précision.

**10. Comment calculez-vous la PR-AUC ?**  
Nous utilisons la précision moyenne non interpolée (AP). Chaque gain de rappel pondère la précision correspondante. Sur le test, elle vaut 0,3947 et la prévalence vaut 19,87 %.

**11. Que signifie une ROC-AUC de 0,7182 ?**  
Elle mesure la capacité à classer un départ devant un maintien, en comptant les égalités pour moitié. Elle ne donne pas le pourcentage de prédictions correctes.

**12. Comment traitez-vous les égalités et les classes absentes ?**  
Nous classons les scores décroissants puis les identifiants croissants et arrondissons la taille du groupe au supérieur. Sans départ, rappel et AP sont indéfinis. La ROC-AUC exige les deux classes.

**13. Pourquoi le tableau de bord et le test donnent-ils des nombres différents ?**  
Le tableau de bord couvre les 5 000 clients. Le test réservé couvre 750 clients. Au seuil retenu, le GRU signale 301 dossiers du test, dont 99 vrais départs.

**14. Que vaut une contribution SHAP de +18,23 ?**  
Elle ajoute 18,23 points de pourcentage par rapport à la référence. La référence de 20,66 % et les dix effets signés avant arrondi reconstituent le score. SHAP ne prouve aucune causalité.

### Agent et déploiement

**15. Où intervient l'intelligence artificielle ?**  
Le GRU apprend le score et SHAP analyse sa variation. LangGraph orchestre les appels et décide des branches selon des règles explicites. Le système fonctionne localement sans LLM.

**16. Pourquoi refuser une remise à un client à haut risque ?**  
Le score indique le risque de départ. Le catalogue impose au moins 12 mois d'ancienneté, un solde nul et aucune promotion récente. Un retard régularisé peut coexister avec un solde nul.

**17. Que se passe-t-il si des données manquent ?**  
Une information absente ne valide aucune condition. Un historique invalide ou une explication incohérente conduit à un contrôle humain sans offre. Un client introuvable suit sa propre branche.

**18. Comment évitez-vous les doublons et les fausses confirmations ?**  
La session conserve l'identifiant de demande et PostgreSQL garantit son unicité. Le backend confirme après validation de la transaction. Une base inaccessible entraîne un message d'échec.

**19. Combien de clients avez-vous fidélisés ?**  
Le projet n'a envoyé aucune offre. Il faudrait comparer les départs à horizon identique entre un groupe recevant la remise et un groupe témoin, puis intégrer le coût de la remise.

**20. Que faudrait-il vérifier avant une utilisation réelle ?**  
Tester des données d'opérateur sur une période ultérieure, contrôler la calibration et les écarts entre segments, protéger les accès et évaluer les offres dans une expérience dédiée.
