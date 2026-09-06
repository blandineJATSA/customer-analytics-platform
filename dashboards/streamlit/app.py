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

TOTAL_CLIENTS_UK = 5334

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
    survival = pd.read_csv(APP_DIR / "survival_curve.csv")
    with open(APP_DIR / "kpis.json") as f:
        kpis = json.load(f)
    return rfm, freq, monthly, survival, kpis


rfm, freq_churn, monthly_history, survival_curve, kpis = load_data()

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
        pct_of_all = nb_total / TOTAL_CLIENTS_UK * 100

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
            (c1, "Clients fidèles suivis", f"{nb_total:,}".replace(",", " "),
             f"{pct_of_all:.0f}% de l'ensemble de nos clients"),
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
        col_evol, col_statut = st.columns([1.2, 1])

        with col_evol:
            st.markdown("##### Comment ça évolue")
            fig = px.line(
                monthly_history, x="mois", y="taux_churn", markers=True,
                labels={"mois": "", "taux_churn": "Taux de churn"},
            )
            fig.update_traces(line_color="#3B5B92", marker=dict(size=7))
            fig.update_layout(
                height=260, yaxis_tickformat=".0%",
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#1F2933", margin=dict(t=0, b=10, l=10, r=10),
            )
            st.plotly_chart(fig, use_container_width=True)
            st.caption(
                "6 coupures mensuelles, fenêtre de 6 mois — même méthode que "
                "le chiffre de référence du projet (29,0 %)."
            )

        with col_statut:
            st.markdown("##### Où en sont ces clients")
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

# =========================================================
# ONGLET 2 — CLIENTS PARTIS
# =========================================================
with tab2:
    partis = rfm_filtre[rfm_filtre["churned"]]
    actifs = rfm_filtre[~rfm_filtre["churned"]]

    if len(partis) == 0:
        st.info("Aucun client parti dans cette sélection.")
    else:
        st.markdown("##### Profil : parti vs actif")
        st.caption("Comparaison des habitudes d'achat, sur la sélection actuelle.")

        profil = pd.DataFrame({
            "Indicateur": ["Nombre de commandes (moyenne)", "CA total (moyenne)", "Jours sans achat (moyenne)"],
            "Client parti": [
                f"{partis['frequency'].mean():.1f}",
                f"{partis['monetary'].mean():.0f} £",
                f"{partis['recency'].mean():.0f} j",
            ],
            "Client actif": [
                f"{actifs['frequency'].mean():.1f}" if len(actifs) else "—",
                f"{actifs['monetary'].mean():.0f} £" if len(actifs) else "—",
                f"{actifs['recency'].mean():.0f} j" if len(actifs) else "—",
            ],
        })
        st.table(profil.set_index("Indicateur"))

        st.write("")
        st.markdown("##### Combien restent actifs, dans le temps")
        st.caption(
            "Cohorte des tout premiers clients Lumièvre (déc. 2009 – fév. 2010), "
            "seule avec assez de recul pour suivre 24 mois complets. Canal "
            "d'acquisition généré (hypothèse assumée, voir onglet À propos)."
        )

        canal_labels = {"spontane": "Arrivé spontanément", "promotion": "Arrivé via promotion"}
        survival_curve_display = survival_curve.copy()
        survival_curve_display["canal_label"] = survival_curve_display["canal"].map(canal_labels)

        fig_survie = px.line(
            survival_curve_display, x="horizon_mois", y="pct_actifs", color="canal_label",
            markers=True,
            labels={"horizon_mois": "Mois après le 1er achat", "pct_actifs": "% encore actifs", "canal_label": ""},
            color_discrete_map={"Arrivé spontanément": "#8CC2A3", "Arrivé via promotion": "#D98B86"},
        )
        fig_survie.update_traces(marker=dict(size=8))
        fig_survie.update_layout(
            height=300, yaxis_tickformat=".0%",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font_color="#1F2933", margin=dict(t=10, b=10, l=10, r=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        )
        st.plotly_chart(fig_survie, use_container_width=True)

        derniere_ligne_spontane = survival_curve[(survival_curve["canal"] == "spontane") & (survival_curve["horizon_mois"] == 24)]
        derniere_ligne_promo = survival_curve[(survival_curve["canal"] == "promotion") & (survival_curve["horizon_mois"] == 24)]
        if len(derniere_ligne_spontane) and len(derniere_ligne_promo):
            ratio = derniere_ligne_spontane["pct_actifs"].values[0] / derniere_ligne_promo["pct_actifs"].values[0]
            st.caption(f"À 24 mois, les clients spontanés sont {ratio:.1f}x plus nombreux à être encore actifs que les clients promo.")


# =========================================================
# ONGLET 3 — MOTIFS DÉPART
# =========================================================
with tab3:
    st.markdown("##### Ce qui pèse le plus dans le risque de départ")
    # st.caption(
    #    "Calculé à partir des coefficients de notre modèle de détection "
    #   "(régression logistique) — pas une supposition, une mesure directe "
    #   "de l'influence de chaque facteur, toutes choses égales par ailleurs."
    #)
    
    fi = pd.read_csv(APP_DIR / "feature_importance.csv")
    fi["couleur"] = fi["direction"].map({"augmente": "#D98B86", "diminue": "#8CC2A3"})

    fig_fi = px.bar(
        fi.sort_values("poids"), x="poids", y="motif", orientation="h", category_orders={"motif": fi.sort_values("poids", ascending=False)["motif"].tolist()},
        color="direction", color_discrete_map={"augmente": "#D98B86", "diminue": "#8CC2A3"},
        labels={"poids": "Poids dans la décision", "motif": ""},
    )
    fig_fi.update_layout(
        height=380, showlegend=True,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font_color="#1F2933", margin=dict(t=10, b=10, l=10, r=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=""),
        xaxis=dict(showticklabels=False),
    )
    st.plotly_chart(fig_fi, use_container_width=True)
    st.caption("En rouge : augmente le risque de départ. En vert : le réduit.")

    st.write("")
    st.markdown("##### Les 4 signaux qui comptent vraiment")
    top4 = fi.head(4)
    cols = st.columns(4)
    for col, (_, row) in zip(cols, top4.iterrows()):
        sens = "augmente" if row["direction"] == "augmente" else "réduit"
        couleur = "#D98B86" if row["direction"] == "augmente" else "#8CC2A3"
        col.markdown(
            f"""<div style="background:{couleur}22; border:1px solid {couleur}55; border-radius:10px; padding:0.8rem; height:100px;">
                    <div style="font-size:12px; font-weight:600; color:{couleur};">{row['motif']}</div>
                    <div style="font-size:11px; color:{couleur}; margin-top:6px;">{sens} le risque</div>
                </div>""",
            unsafe_allow_html=True,
        )



# =========================================================
# ONGLET 4 — CLIENT À RISQUE
# =========================================================
with tab4:
    if len(rfm_filtre) == 0:
        st.warning("Aucun client ne correspond à cette combinaison de filtres.")
    else:
        st.markdown("##### Répartition par niveau de risque")
        seg_stats = (
            rfm_filtre.groupby("segment", observed=True)
            .agg(n=("customer_id", "count"), ca=("monetary", "mean"))
            .reindex(["à_risque_critique", "à_surveiller", "sain"])
        )
        seg_labels = {"à_risque_critique": "À risque critique", "à_surveiller": "À surveiller", "sain": "Sain"}
        seg_colors = {"à_risque_critique": "#D98B86", "à_surveiller": "#E3C182", "sain": "#8CC2A3"}
        seg_order = {"à_risque_critique": 0, "à_surveiller": 1, "sain": 2}

        s1, s2, s3 = st.columns(3)
        for col, seg in zip([s1, s2, s3], seg_stats.index):
            row = seg_stats.loc[seg]
            if pd.isna(row["n"]) or row["n"] == 0:
                continue
            color = seg_colors[seg]
            col.markdown(
                f"""<div style="background:{color}22; border:1px solid {color}55; border-radius:12px; padding:1rem;">
                        <div style="color:{color}; font-weight:700; font-size:13px; margin-bottom:8px;">{seg_labels[seg].upper()}</div>
                        <div style="display:flex; justify-content:space-between; align-items:baseline;">
                            <span style="color:{color}; font-weight:700; font-size:22px;">{int(row['n'])} clients</span>
                            <span style="color:{color}; font-weight:700; font-size:18px;">{row['ca']:.0f}£</span>
                        </div>
                        <div style="color:{color}; font-size:11px; opacity:0.85; text-align:right;">CA moyen</div>
                    </div>""",
                unsafe_allow_html=True,
            )

        st.write("")
        st.markdown("##### Pourquoi ce classement ?")
        st.caption(
            "Chaque client est positionné selon deux critères : depuis combien de "
            "temps il n'a pas acheté (axe horizontal) et combien il a dépensé au "
            "total (axe vertical). Un client en bas à droite — longtemps silencieux "
            "et peu dépensier — est le profil le plus à risque."
        )
        fig_scatter = px.scatter(
            rfm_filtre, x="recency", y="monetary", color="segment",
            color_discrete_map=seg_colors,
            labels={"recency": "Jours sans achat", "monetary": "CA total (£)", "segment": "Segment"},
            hover_data={"customer_id": True},
        )
        fig_scatter.for_each_trace(lambda t: t.update(name=seg_labels.get(t.name, t.name)))
        fig_scatter.update_layout(
            height=380, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font_color="#1F2933", margin=dict(t=10, b=10, l=10, r=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        )
        st.plotly_chart(fig_scatter, use_container_width=True)

        st.write("")
        st.markdown("##### Détail par client")
        st.caption("Triés par niveau de risque d'abord (critique en premier), puis par CA décroissant.")
        table_df = rfm_filtre[["customer_id", "segment", "recency", "frequency", "monetary", "churned"]].copy()
        table_df["_ordre_risque"] = table_df["segment"].map(seg_order)
        table_df = table_df.sort_values(["_ordre_risque", "monetary"], ascending=[True, False])
        table_df["segment"] = table_df["segment"].map(seg_labels)
        table_df = table_df.drop(columns="_ordre_risque").rename(columns={
            "customer_id": "Client", "segment": "Segment", "recency": "Jours sans achat",
            "frequency": "Nb de commandes", "monetary": "CA (£)", "churned": "A déjà quitté",
        })
        st.dataframe(table_df.head(100).style.format({"CA (£)": "{:.0f}"}), use_container_width=True, height=380)
        st.caption(f"{len(table_df)} clients au total dans la sélection — 100 premiers affichés.")

# =========================================================
# ONGLET 5 — À CONTACTER
# =========================================================
with tab5:
    a_contacter = rfm_filtre[rfm_filtre["segment"] != "sain"].copy()

    if len(a_contacter) == 0:
        st.success("Aucun client à contacter dans cette sélection — tous vont bien.")
    else:
        recommandations = {
            "à_risque_critique": "Offre de réactivation ciblée",
            "à_surveiller": "Contenu personnalisé, sans remise",
        }
        a_contacter["Action recommandée"] = a_contacter["segment"].map(recommandations)

        budget_total = a_contacter["monetary"].sum()
        nb_critique = int((a_contacter["segment"] == "à_risque_critique").sum())

        c1, c2, c3 = st.columns(3)
        kpi_data = [
            (c1, "Clients à contacter", f"{len(a_contacter):,}".replace(",", " "), "à risque critique + à surveiller"),
            (c2, "Dont priorité haute", f"{nb_critique:,}".replace(",", " "), "à risque critique — à traiter en premier"),
            (c3, "CA en jeu", f"{budget_total/1000:.0f} k£", "somme du CA de ces clients"),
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
        st.markdown("##### Liste à donner au marketing")
        st.caption("Triée par niveau de risque, puis par CA décroissant — commencer en haut de la liste.")

        seg_order_contact = {"à_risque_critique": 0, "à_surveiller": 1}
        seg_labels_contact = {"à_risque_critique": "À risque critique", "à_surveiller": "À surveiller"}
        table_df2 = a_contacter[["customer_id", "segment", "monetary", "recency", "Action recommandée"]].copy()
        table_df2["_ordre"] = table_df2["segment"].map(seg_order_contact)
        table_df2 = table_df2.sort_values(["_ordre", "monetary"], ascending=[True, False])
        table_df2["segment"] = table_df2["segment"].map(seg_labels_contact)
        table_df2 = table_df2.drop(columns="_ordre").rename(columns={
            "customer_id": "Client", "segment": "Segment",
            "monetary": "CA (£)", "recency": "Jours sans achat",
        })
        st.dataframe(table_df2.style.format({"CA (£)": "{:.0f}"}), use_container_width=True, height=420)

        st.download_button(
            "Télécharger la liste (CSV)",
            table_df2.to_csv(index=False).encode("utf-8"),
            file_name="clients_a_contacter.csv",
            mime="text/csv",
        )

# =========================================================
# ONGLET 7 — À PROPOS
# =========================================================
with tab7:
    st.markdown("##### Nos définitions")
    st.markdown(
        """
        **Client fidèle** — un client ayant passé au moins 3 commandes.
        2 349 clients concernés sur les 5 334 clients UK au total.

        **Client parti** — un client fidèle qui n'a rien racheté pendant les
        6 mois suivant une date de référence fixe (pas simplement "X jours sans
        achat" — cette méthode plus simple a été testée puis abandonnée, elle
        surestimait fortement le nombre de départs).

        **CA (valeur client)** — ce qu'il a dépensé chez Lumièvre sur la
        période observée, hors comptes professionnels (revendeurs).
        """
    )

    st.write("")
    st.markdown("##### Ce qui est réel, ce qui est simulé")
    col_reel, col_sim = st.columns(2)
    with col_reel:
        st.success(
            "**Réel — issu de nos ventes**\n\n"
            "Les commandes, les montants, les clients, les produits, les dates. "
            "5 334 clients, 2 349 fidèles, 29,0 % de churn.",
            icon="✅",
        )
    with col_sim:
        st.warning(
            "**Simulé — à construire**\n\n"
            "Le canal d'acquisition des clients (hypothèse assumée), "
            "l'explication détaillée des motifs de départ, les résultats "
            "de campagnes réelles.",
            icon="🛠️",
        )

    st.write("")
    st.markdown("##### Ce que ce dashboard ne fait pas (encore)")
    st.markdown(
        """
        - Il ne couvre que le marché Royaume-Uni (92 % du volume réel) — un choix
          de périmètre assumé, pas une limite de qualité des données
        - Il ne dit pas quelle offre proposer précisément — il dit qui contacter
          et pourquoi ; le contenu de l'offre reste une décision marketing
        - Il ne se met pas à jour en temps réel — les chiffres affichés sont un
          instantané, actualisé manuellement pour l'instant
        """
    )

    st.write("")
    st.caption(
        "Modèle de détection : régression logistique, recall 70 %, "
        "comparée objectivement à la méthode simple précédente et à une "
        "alternative plus complexe avant d'être retenue."
    )

# =========================================================
# ONGLET 6 — PERFORMANCE
# =========================================================
with tab6:
    st.warning(
        "**Résultats simulés** — aucune vraie campagne n'a encore été lancée. "
        "Les taux ci-dessous sont des hypothèses posées en cadrage (Phase 1), "
        "pas des chiffres mesurés. Cet onglet deviendra réel dès qu'une "
        "campagne aura vraiment été envoyée et son résultat suivi.",
        icon="⚠️",
    )

    population = rfm_filtre[rfm_filtre["segment"] != "sain"]
    nb_total = len(population)

    if nb_total == 0:
        st.info("Aucun client dans cette sélection pour simuler une campagne.")
    else:
        # Hypothèses de cadrage (Phase 1) : 25% de réactivation chez les
        # clients contactés. Le taux "naturel" (sans action) est une nouvelle
        # hypothèse, posée ici pour donner un point de comparaison — sans
        # elle, on ne pourrait pas dire si la campagne sert à quelque chose.
        TAUX_RETOUR_CONTACTES = 0.25
        TAUX_RETOUR_NATUREL = 0.10

        pct_contactes = 0.80
        nb_contactes = round(nb_total * pct_contactes)
        nb_temoin = nb_total - nb_contactes

        st.markdown("##### Sur 100 clients à risque, combien reviennent ?")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(
                f"""<div class="kpi-card">
                        <div class="kpi-label">Clients contactés</div>
                        <div class="kpi-value">{TAUX_RETOUR_CONTACTES*100:.0f} / 100</div>
                        <div class="kpi-sub">reviennent après la campagne</div>
                    </div>""",
                unsafe_allow_html=True,
            )
        with col2:
            st.markdown(
                f"""<div class="kpi-card">
                        <div class="kpi-label">Groupe témoin (non contactés)</div>
                        <div class="kpi-value">{TAUX_RETOUR_NATUREL*100:.0f} / 100</div>
                        <div class="kpi-sub">reviennent sans rien faire</div>
                    </div>""",
                unsafe_allow_html=True,
            )

        ratio = TAUX_RETOUR_CONTACTES / TAUX_RETOUR_NATUREL
        st.caption(
            f"La campagne ramènerait {ratio:.1f}x plus de clients que si on ne "
            f"faisait rien — c'est cette comparaison qui prouve l'utilité de l'action, "
            f"pas le chiffre brut des contactés seul."
        )

        st.write("")
        st.markdown("##### Ce que ça représenterait")
        ca_moyen = population["monetary"].mean()
        clients_sauves_net = nb_contactes * (TAUX_RETOUR_CONTACTES - TAUX_RETOUR_NATUREL)
        ca_preserve = clients_sauves_net * ca_moyen

        c1, c2, c3 = st.columns(3)
        kpi_data = [
            (c1, "Clients ciblés", f"{nb_contactes:,}".replace(",", " "), "80% de la sélection, 20% en témoin"),
            (c2, "Clients sauvés (effet net)", f"{clients_sauves_net:.0f}", "au-delà de ce qui serait revenu seul"),
            (c3, "CA préservé estimé", f"{ca_preserve/1000:.0f} k£", "basé sur le CA moyen de la sélection"),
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
st.markdown(
    """<div class="footer-note">Lumièvre — Customer Analytics Platform</div>""",
    unsafe_allow_html=True,
)