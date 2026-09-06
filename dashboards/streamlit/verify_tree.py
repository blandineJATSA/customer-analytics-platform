# Décomposition finale de la perte de CA en 3 facteurs (méthode "waterfall") :
# combien vient de la disparition de clients, combien de la baisse de
# fréquence chez les survivants, combien du panier moyen.
# "Avant" = les 2 349 clients fidèles (avant qu'on sache qui va churner).
# "Après" = seulement les 1 667 qui sont restés actifs.
import pandas as pd
import pandas_gbq

PROJECT_ID = "starlit-gift-504722-c7"
CUTOFF = pd.Timestamp("2011-06-10")

# "Avant" : TOUS les clients fidèles (2 349), leur comportement en observation
query_avant = f"""
SELECT o.customer_id,
       MIN(o.invoice_date) AS first_purchase,
       COUNT(DISTINCT o.invoice_id) AS nb_cmd,
       SUM(o.total_price) AS revenue
FROM `{PROJECT_ID}.lumievre_intermediate.int_transactions_cleaned` o
JOIN `{PROJECT_ID}.lumievre_intermediate.int_churn_labels` a
  ON o.customer_id = a.customer_id
WHERE o.invoice_date < '2011-06-10' AND a.is_loyal
GROUP BY o.customer_id
"""

# "Après" : seulement les 1 667 restés actifs, leur comportement en label
query_apres = f"""
SELECT l.customer_id,
       COUNT(DISTINCT l.invoice_id) AS nb_cmd,
       SUM(l.total_price) AS revenue
FROM `{PROJECT_ID}.lumievre_intermediate.int_transactions_cleaned` l
JOIN `{PROJECT_ID}.lumievre_intermediate.int_churn_labels` a
  ON l.customer_id = a.customer_id
WHERE l.invoice_date >= '2011-06-10'
  AND l.invoice_date < TIMESTAMP_ADD(TIMESTAMP('2011-06-10'), INTERVAL 180 DAY)
  AND a.is_loyal AND NOT a.churned
GROUP BY l.customer_id
"""

avant = pandas_gbq.read_gbq(query_avant, project_id=PROJECT_ID)
apres = pandas_gbq.read_gbq(query_apres, project_id=PROJECT_ID)

avant["revenue"] = avant["revenue"].astype(float)
apres["revenue"] = apres["revenue"].astype(float)

avant["first_purchase"] = pd.to_datetime(avant["first_purchase"]).dt.tz_localize(None)
avant["tenure_years"] = (CUTOFF - avant["first_purchase"]).dt.days / 365.25

N_avant = len(avant)
freq_avant = avant["nb_cmd"].sum() / avant["tenure_years"].sum()
panier_avant = avant["revenue"].sum() / avant["nb_cmd"].sum()

N_apres = len(apres)
freq_apres = apres["nb_cmd"].sum() / (N_apres * (180 / 365.25))
panier_apres = apres["revenue"].sum() / apres["nb_cmd"].sum()

print(f"AVANT : {N_avant} clients, {freq_avant:.2f} cmd/an, panier {panier_avant:.0f}£")
print(f"APRÈS : {N_apres} clients, {freq_apres:.2f} cmd/an, panier {panier_apres:.0f}£")

ca_avant = N_avant * freq_avant * panier_avant
ca_apres = N_apres * freq_apres * panier_apres
perte_totale = ca_avant - ca_apres

# Décomposition en 3 effets séquentiels (waterfall)
effet_clients = (N_apres - N_avant) * freq_avant * panier_avant
effet_frequence = N_apres * (freq_apres - freq_avant) * panier_avant
effet_panier = N_apres * freq_apres * (panier_apres - panier_avant)

print(f"\nCA annualisé avant : {ca_avant:,.0f} £")
print(f"CA annualisé après : {ca_apres:,.0f} £")
print(f"Perte totale : {perte_totale:,.0f} £\n")

for nom, effet in [("Clients qui disparaissent", effet_clients),
                    ("Fréquence d'achat", effet_frequence),
                    ("Panier moyen", effet_panier)]:
    print(f"{nom:30s} {effet:>12,.0f} £  ({effet/perte_totale*100:>5.1f}% de la perte)")