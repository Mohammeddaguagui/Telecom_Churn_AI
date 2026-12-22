"""Résultats de l'expérience sauvegardée. Aucun réentraînement."""

import pandas as pd
import streamlit as st

from app import charts
from app.components import cards, facts, fmt, header, pct, title
from app.services import test_curves
from src.backend import model_performance


def render(api):
    report = api.performance() if api else model_performance()
    m, selection = report["metrics"], report["selection"]
    header(5, f"Résultats sur le jeu de test réservé · {m['model_version']}")
    if api and not report["matches_loaded_model"]:
        st.warning("Les résultats publiés concernent une autre version que le modèle actif.")
    cards([
        ("ROC-AUC", fmt(m["roc_auc"], 3), "Qualité du classement", "curve", "blue"),
        ("PR-AUC", fmt(m["pr_auc_ap"], 3), "Précision moyenne (AP)", "target", "green"),
        ("Recall@10%", pct(m["recall_at_10"]), f"{m['top_departures']} départs retrouvés sur {m['departures']}", "score", "orange"),
        ("Clients du test", fmt(m["customers"]), f"{pct(m['prevalence'])} de départs observés", "people", "blue"),
    ])
    try:
        curves = test_curves(m)
    except (ValueError, KeyError, OSError):
        curves = None
    if curves is None:
        st.warning("Scores de test absents ou incohérents avec le rapport. Les courbes ne sont pas affichées.")
    else:
        fpr, tpr, recall, precision = curves
        left, right = st.columns(2)
        with left.container(key="panel_roc"):
            title("Courbe ROC", "Capacité à classer les départs au-dessus des maintiens.")
            charts.curve(fpr, tpr, "Taux de faux positifs", "Taux de vrais positifs", "roc")
        with right.container(key="panel_pr"):
            title("Courbe précision-rappel", "Précision moyenne pondérée par les gains de rappel, sans interpolation.")
            charts.curve(recall, precision, "Rappel", "Précision", "pr", step=True)
    left, right = st.columns(2)
    with left.container(key="panel_matrix"):
        title("Matrice de confusion", f"Seuil de {pct(m['threshold'])} choisi sur la validation")
        charts.confusion(m["confusion"])
        st.caption(f"{m['confusion']['fp']} fausses alertes et {m['confusion']['fn']} départs manqués à ce seuil.")
    arch = selection["architecture"]
    train = pd.DataFrame(report["training_history"])
    train = train[train.hidden_size == arch["hidden_size"]].sort_values("epoch")
    with right.container(key="panel_loss"):
        title("Évolution de la perte", f"GRU à {arch['hidden_size']} unités · Époque retenue en pointillé")
        if train.empty:
            st.info("Pas de journal pour cette architecture.")
        else:
            charts.learning(train, selection["epoch"])
            st.caption("La perte mesure l’erreur du réseau. Une valeur plus basse indique une erreur plus faible.")
    left, right = st.columns(2)
    with left.container(key="panel_classes"):
        title("Distribution des classes", "Résiliation observée sur les clients du test")
        charts.donut(["Maintien", "Départ"], [m["stayed"], m["departures"]],
                     [charts.BLUE, charts.ORANGE], "classes", 170)
        st.write(f"Parmi les {m['top_count']} scores les plus élevés, {m['top_departures']} clients sont partis. "
                 f"Ces départs représentent {pct(m['recall_at_10'])} des {m['departures']} départs du test (Recall@10%).")
    with right.container(key="panel_arch"):
        title("Architecture du modèle", "GRU suivi d’une couche linéaire et d’une sigmoïde à l’inférence")
        layers = api.model_info()["layers"] if report.get("matches_loaded_model") else "Non vérifié"
        facts([("Variables encodées", arch["input_size"]), ("Séquence", f"{arch['months']} mois"),
               ("Couches GRU", layers), ("Unités cachées", arch["hidden_size"]),
               ("Époques exécutées", train.epoch.nunique() or "Inconnu"), ("Époque retenue", selection["epoch"]),
               ("Fonction de perte", selection["loss"]), ("Optimiseur", selection["optimizer"])])
    with st.container(key="panel_limits"):
        title("Limites scientifiques")
        st.write("Les données sont synthétiques et couvrent une seule période. Ces résultats ne garantissent "
                 "ni la performance sur de futurs clients réels ni l’efficacité commerciale d’une offre. "
                 "Les explications SHAP sont individuelles. Aucune importance globale n’a été calculée.")
