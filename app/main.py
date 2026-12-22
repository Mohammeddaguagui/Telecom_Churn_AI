"""Entrée de Telecom Retention AI. Lancer depuis la racine avec streamlit run app/main.py."""

import logging
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

st.set_page_config(page_title="Telecom Retention AI", page_icon=":material/network_intelligence:",
                   layout="wide", initial_sidebar_state="expanded")

from app.components import sidebar, style
from app.services import backend, portfolio, stamp
from app.views import dashboard
from src.backend import current_model
from src.database.local import start_database


def main():
    style()
    st.session_state.setdefault("view", 0)
    st.session_state.setdefault("client", "C01650")
    page = st.session_state.view
    version = stamp()
    api = None
    db_ok = model_ok = False
    try:
        with st.spinner("Connexion à PostgreSQL et chargement du modèle…"):
            api = backend(version)
            info = api.model_info()
            model_ok = True
            api.dashboard()
            db_ok = True
    except Exception as error:
        logging.getLogger(__name__).warning("Initialisation impossible (%s)", type(error).__name__)
        if api is None:
            try:
                current_model()
                model_ok = True
            except Exception:
                pass
            try:
                start_database()
                db_ok = True
            except Exception:
                pass
    sidebar(db_ok, model_ok)
    if (api is None or not db_ok) and page != 5:
        if not db_ok:
            st.error("PostgreSQL inaccessible. Vérifiez la configuration locale puis réessayez.")
        if not model_ok:
            st.error("GRU indisponible. Vérifiez les fichiers du modèle et de préparation des données.")
        if db_ok and model_ok:
            st.error("Initialisation impossible. Vérifiez le catalogue des offres et les historiques locaux.")
        if st.button("Réessayer"):
            backend.clear()
            portfolio.clear()
            st.rerun()
        return
    try:
        if page <= 3:
            with st.spinner("Calcul des scores du portefeuille…"):
                clients, history = portfolio(api, version, info["version"], info["threshold"])
        if page == 0:
            dashboard.render(api, clients, history, info)
        elif page == 1:
            from app.views import customers
            customers.render(api, clients)
        elif page == 2:
            from app.views import analysis
            analysis.render(api, clients, info)
        elif page == 3:
            from app.views import agent
            agent.render(api, clients, info)
        elif page == 4:
            from app.views import decisions
            decisions.render(api)
        else:
            from app.views import performance
            performance.render(api)
    except (ValueError, LookupError, FileNotFoundError) as error:
        logging.getLogger(__name__).warning("Vue %s indisponible (%s)", page, type(error).__name__)
        st.error("Données absentes ou incohérentes. Vérifiez le dossier sélectionné.")
    except Exception as error:
        logging.getLogger(__name__).warning("Vue %s indisponible (%s)", page, type(error).__name__)
        st.error("Chargement impossible. Vérifiez les données locales et la connexion à PostgreSQL.")
    st.session_state.last_page = page


main()
