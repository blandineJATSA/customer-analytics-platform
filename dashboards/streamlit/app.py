"""
Lumièvre — Customer Analytics Platform
Application multi-écrans, un onglet par question métier.
Lancer avec :  streamlit run app.py
"""

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).resolve().parent

st.set_page_config(
    page_title="Lumièvre — Customer Analytics",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .main { background-color: #FFFFFF; }
    .block-container { padding-top: 1.5rem; padding-bottom: 3rem; max-width: 1200px; }
    .hero {
        background: linear-gradient(120deg, #3B5B92 0%, #1CA7A0 100%);
        padding: 1.4rem 1.6rem; border-radius: 14px; margin-bottom: 1rem;
    }
    .hero h1 { color: white; font-size: 1.5rem; margin: 0 0 4px 0; }
    .hero p { color: #E4ECF5; font-size: 0.85rem; margin: 0; }
    .headline-card {
        background: #FDF2F2; border-left: 4px solid #C0524E; border-radius: 10px;
        padding: 1rem 1.3rem; margin: 1rem 0;
    }
    .headline-title { font-size: 17px; font-weight: 700; color: #A5423F; margin: 0 0 4px 0; }
    .headline-sub { font-size: 13px; color: #6B7280; margin: 0; }
    .kpi-card {
        background: #F7F9FB; border: 1px solid #E2E7ED; border-radius: 12px;
        padding: 1rem; text-align: left; min-height: 110px;
    }
    .kpi-label { color: #6B7280; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.03em; margin-bottom: 0.3rem; }
    .kpi-value { color: #1F2933; font-size: 1.7rem; font-weight: 700; }
    .kpi-sub { color: #6B7280; font-size: 0.78rem; margin-top: 0.2rem; }
    .status-row { display: flex; align-items: center; gap: 10px; padding: 6px 0; font-size: 14px; }
    .dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
    .footer-note { color: #9CA3AF; font-size: 0.78rem; text-align: center; margin-top: 2.5rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data():
    rfm = pd.read_csv(APP_DIR / "rfm_demo.csv")
    freq = pd.read_csv(APP_DIR / "churn_by_frequency.csv")
    monthly = pd.read_csv(APP_DIR / "churn_monthly_history.csv")
    with open(APP_DIR / "kpis.json") as f:
        kpis = json.load(f)
    return rfm, freq, monthly, kpis


rfm, freq_churn, monthly_history, kpis = load_data()

# --- Bandeau ---
st.markdown(
    """
    <div class="hero">
        <h1>Lumièvre — Suivi de nos clients fidèles</h1>
        <p>Données arrêtées au 09/12/2011 · Périmètre Royaume-Uni</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Filtres réels ---
f1, f2, f3 = st.columns([1, 1, 2])

with f1:
    segment_filtre = st.selectbox(
        "Segment", ["Tous", "sain", "à_surveiller", "à_risque_critique"],
        format_func=lambda s: {"Tous": "Tous", "sain": "Sain",
                                "à_surveiller": "À surveiller",
                                "à_risque_critique": "À risque critique"}[s],
    )
with f2:
    valeur_filtre = st.selectbox(
        "Valeur client", ["Toutes", "Élevée (>2000£)", "Moyenne (500-2000£)", "Faible (<500£)"]
    )
with f3:
    st.markdown(
        "<div style='padding-top: 1.8rem; color:#6B7280; font-size:13px;'>"
        "Périmètre : Royaume-Uni · Données au 09/12/2011</div>",
        unsafe_allow_html=True,
    )

# Application réelle des filtres sur les données
rfm_filtre = rfm.copy()
if segment_filtre != "Tous":
    rfm_filtre = rfm_filtre[rfm_filtre["segment"] == segment_filtre]
if valeur_filtre == "Élevée (>2000£)":
    rfm_filtre = rfm_filtre[rfm_filtre["monetary"] > 2000]
elif valeur_filtre == "Moyenne (500-2000£)":
    rfm_filtre = rfm_filtre[rfm_filtre["monetary"].between(500, 2000)]
elif valeur_filtre == "Faible (<500£)":
    rfm_filtre = rfm_filtre[rfm_filtre["monetary"] < 500]

st.write("")

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(
    ["Vue d'ensemble", "Clients partis", "Motifs départ", "Client à risque",
     "À contacter", "Performance", "À propos"]
)

# =========================================================
# ONGLET 1 — VUE D'ENSEMBLE
# =========================================================
with tab1:
    if len(rfm_filtre) == 0:
        st.warning("Aucun client ne correspond à cette combinaison de filtres.")
    else:
        nb_churn = int(rfm_filtre["churned"].sum())
        nb_total = len(rfm_filtre)
        pct_churn = nb_churn / nb_total

        st.markdown(
            f"""
            <div class="headline-card">
                <p class="headline-title">{nb_churn} de nos clients fidèles n'achètent plus</p>
                <p class="headline-sub">C'est {pct_churn*100:.0f} % de la sélection actuelle ({nb_total} clients).</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c1, c2, c3 = st.columns(3)
        kpi_data = [
            (c1, "Clients fidèles suivis", f"{nb_total:,}".replace(",", " "), "selon les filtres actifs"),
            (c2, "Sur 10 clients, combien partis", f"{pct_churn*10:.1f}", "taux mesuré sur la sélection"),
            (c3, "CA perdu (clients partis)", f"{rfm_filtre.loc[rfm_filtre['churned'], 'monetary'].sum()/1000:.0f} k£", "sur la sélection actuelle"),
        ]
        for col, label, value, sub in kpi_data:
            col.markdown(
                f"""<div class="kpi-card">
                        <div class="kpi-label">{label}</div>
                        <div class="kpi-value">{value}</div>
                        <div class="kpi-sub">{sub}</div>
                    </div>""",
                unsafe_allow_html=True,
            )

        st.write("")
        st.markdown("##### Où en sont ces clients ?")

        status_map = [
            ("sain", "Vont bien", "#8CC2A3"),
            ("à_surveiller", "Commencent à s'éloigner", "#E3C182"),
            ("à_risque_critique", "Ne commandent plus / très à risque", "#D98B86"),
        ]
        counts = rfm_filtre["segment"].value_counts()
        for seg_key, seg_label, color in status_map:
            n = int(counts.get(seg_key, 0))
            st.markdown(
                f"""<div class="status-row">
                        <span class="dot" style="background:{color};"></span>
                        <span>{seg_label}</span>
                        <span style="margin-left:auto; font-weight:600;">{n}</span>
                    </div>""",
                unsafe_allow_html=True,
            )

        st.write("")
        st.markdown("##### Évolution du taux de churn, mois après mois")
        fig = px.line(
            monthly_history, x="mois", y="taux_churn", markers=True,
            labels={"mois": "", "taux_churn": "Taux de churn"},
        )
        fig.update_traces(line_color="#3B5B92", marker=dict(size=8))
        fig.update_layout(
            height=280, yaxis_tickformat=".0%",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font_color="#1F2933", margin=dict(t=10, b=10, l=10, r=10),
        )
        st.plotly_chart(fig, use_container_width=True)
        st.caption(
            "Calculé sur 6 coupures mensuelles (janvier à juin 2011), fenêtre de "
            "vérification de 6 mois — même méthode que le chiffre de référence du projet (29,0 %)."
        )

# =========================================================
# ONGLETS SUIVANTS — en préparation
# =========================================================
for tab, name in [
    (tab2, "Clients partis"), (tab3, "Motifs départ"), (tab4, "Client à risque"),
    (tab5, "À contacter"), (tab6, "Performance"), (tab7, "À propos"),
]:
    with tab:
        st.info(f"Écran « {name} » en cours de construction — prochaine étape.", icon="🚧")

st.markdown(
    """<div class="footer-note">Lumièvre — Customer Analytics Platform</div>""",
    unsafe_allow_html=True,
)