# Calcule le taux de churn mois par mois, en répétant la méthode de
# coupure temporelle (ADR-002) à 12 dates de référence successives,
# au lieu d'une seule. Nécessaire pour l'historique et la courbe d'évolution.
from pathlib import Path

import pandas as pd
import pandas_gbq

PROJECT_ID = "starlit-gift-504722-c7"
OUT_DIR = Path(__file__).resolve().parent

# On récupère les commandes brutes déjà nettoyées (une ligne = une commande)
orders = pandas_gbq.read_gbq(f"""
    SELECT DISTINCT customer_id, invoice_id, invoice_date
    FROM `{PROJECT_ID}.lumievre_intermediate.int_transactions_cleaned`
""", project_id=PROJECT_ID)
orders["invoice_date"] = pd.to_datetime(orders["invoice_date"]).dt.tz_localize(None)

LABEL_WINDOW_DAYS = 180  # 6 mois — cohérence avec la méthode de référence du projet (ADR-002
derniere_date_reelle = orders["invoice_date"].max()

# On ne garde que les coupures dont la fenêtre de 90 jours est ENTIÈREMENT
# couverte par les vraies données — sinon biais de censure (déjà rencontré
# et corrigé en Phase 1, ADR-002). Avec des données jusqu'à début décembre
# 2011, les 3 derniers mois de l'année n'ont pas assez de "futur" disponible.
toutes_coupures = pd.date_range("2011-01-01", "2011-12-01", freq="MS")
cutoffs = [
    c for c in toutes_coupures
    if c + pd.Timedelta(days=LABEL_WINDOW_DAYS) <= derniere_date_reelle
]
print(f"Coupures retenues (fenêtre complète disponible) : {len(cutoffs)} sur {len(toutes_coupures)}")


rows = []
for cutoff in cutoffs:
    obs = orders[orders["invoice_date"] < cutoff]
    label_end = cutoff + pd.Timedelta(days=LABEL_WINDOW_DAYS)
    label = orders[(orders["invoice_date"] >= cutoff) & (orders["invoice_date"] < label_end)]

    eligible = obs.groupby("customer_id")["invoice_id"].nunique()
    loyal_ids = eligible[eligible >= 3].index
    if len(loyal_ids) == 0:
        continue

    returned_ids = set(label[label["customer_id"].isin(loyal_ids)]["customer_id"].unique())
    nb_loyal = len(loyal_ids)
    nb_churn = nb_loyal - len(returned_ids)

    rows.append({
        "mois": cutoff.strftime("%Y-%m"),
        "nb_loyal": nb_loyal,
        "nb_churn": nb_churn,
        "taux_churn": nb_churn / nb_loyal,
    })

historique = pd.DataFrame(rows)
historique.to_csv(OUT_DIR / "churn_monthly_history.csv", index=False)
print(historique)