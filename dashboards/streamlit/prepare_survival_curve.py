# Courbe de survie sur UNE SEULE cohorte fixe (clients dont le 1er achat a eu
# lieu entre déc. 2009 et fév. 2010 — la seule cohorte avec 24 mois complets
# de recul disponible). Corrige le problème de la version précédente, qui
# mélangeait des cohortes différentes à chaque horizon et produisait une
# courbe qui remontait de façon incohérente.
from pathlib import Path

import pandas as pd
import pandas_gbq

PROJECT_ID = "starlit-gift-504722-c7"
OUT_DIR = Path(__file__).resolve().parent
HORIZONS_MOIS = [6, 12, 18, 24]
COHORTE_DEBUT = pd.Timestamp("2009-12-01")
COHORTE_FIN = pd.Timestamp("2010-03-01")  # exclusif

orders = pandas_gbq.read_gbq(f"""
    SELECT o.customer_id, o.invoice_date, a.acquisition_channel
    FROM `{PROJECT_ID}.lumievre_intermediate.int_transactions_cleaned` o
    JOIN `{PROJECT_ID}.lumievre_staging.stg_crm__acquisition_channel` a
      ON o.customer_id = a.customer_id
""", project_id=PROJECT_ID)
orders["invoice_date"] = pd.to_datetime(orders["invoice_date"]).dt.tz_localize(None)

first_purchase = orders.groupby("customer_id").agg(
    first_date=("invoice_date", "min"),
    channel=("acquisition_channel", "first"),
).reset_index()

# La cohorte fixe : uniquement les tout premiers clients
cohorte = first_purchase[
    (first_purchase["first_date"] >= COHORTE_DEBUT) & (first_purchase["first_date"] < COHORTE_FIN)
]
print(f"Taille de la cohorte : {len(cohorte)} clients")
print(cohorte["channel"].value_counts())

rows = []
for horizon in HORIZONS_MOIS:
    horizon_days = horizon * 30
    for channel in ["spontane", "promotion"]:
        sous_groupe = cohorte[cohorte["channel"] == channel]
        if len(sous_groupe) == 0:
            continue

        actifs = 0
        for _, client in sous_groupe.iterrows():
            fenetre_fin = client["first_date"] + pd.Timedelta(days=horizon_days)
            fenetre_debut = fenetre_fin - pd.Timedelta(days=90)
            a_achete = orders[
                (orders["customer_id"] == client["customer_id"]) &
                (orders["invoice_date"] >= fenetre_debut) &
                (orders["invoice_date"] <= fenetre_fin)
            ]
            if len(a_achete) > 0:
                actifs += 1

        rows.append({
            "horizon_mois": horizon,
            "canal": channel,
            "nb_clients": len(sous_groupe),
            "pct_actifs": actifs / len(sous_groupe),
        })

survie = pd.DataFrame(rows)
survie.to_csv(OUT_DIR / "survival_curve.csv", index=False)
print(survie)