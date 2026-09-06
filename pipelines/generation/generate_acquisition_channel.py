# Génère le canal d'acquisition de chaque client — donnée absente des sources
# originales, nécessaire pour l'onglet "Clients partis" du dashboard.
# Hypothèse assumée et documentée (pas un fait mesuré) : un client acquis via
# une promotion est en moyenne moins fidèle qu'un client venu spontanément
# (fait connu en marketing : l'attrait prix ne crée pas d'attachement à la
# marque). Corrélation modérée, pas absolue.
from pathlib import Path
import random

import pandas as pd

random.seed(42)
PROJECT_ROOT = Path(__file__).resolve().parents[2]

crm = pd.read_parquet(PROJECT_ROOT / "data" / "generated" / "crm_customers.parquet")
churn_labels = pd.read_parquet(PROJECT_ROOT / "data" / "processed" / "churn_labels.parquet")
churned_customers = set(churn_labels.loc[churn_labels["Churned"], "Customer ID"])

real_customer_ids = crm["customer_id"].unique()

rows = []
for cid in real_customer_ids:
    if cid in churned_customers:
        # Client parti : plus de chances d'avoir été acquis via promo
        channel = random.choices(["spontane", "promotion"], weights=[0.45, 0.55])[0]
    else:
        # Client resté : plus de chances d'être venu spontanément
        channel = random.choices(["spontane", "promotion"], weights=[0.65, 0.35])[0]
    rows.append({"customer_id": cid, "acquisition_channel": channel})

acquisition = pd.DataFrame(rows)
acquisition.to_parquet(PROJECT_ROOT / "data" / "generated" / "customer_acquisition.parquet", index=False)

print("Canal d'acquisition généré :", acquisition.shape)
print(acquisition["acquisition_channel"].value_counts())
print()
print("Vérification de la tendance injectée :")
merged = acquisition.merge(churn_labels.rename(columns={"Customer ID": "customer_id"}), on="customer_id")
print(merged.groupby("acquisition_channel")["Churned"].mean())