# Explicabilité du modèle : on réentraîne la régression logistique (même
# méthode que Phase 10) et on lit directement ses coefficients — c'est
# justement pour ça qu'on avait choisi ce modèle plutôt qu'un Random Forest
# (ADR-012). Un coefficient positif = augmente le risque de churn,
# négatif = le réduit.
from pathlib import Path

import pandas as pd
import pandas_gbq
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

PROJECT_ID = "starlit-gift-504722-c7"
OUT_DIR = Path(__file__).resolve().parent

# Traduction des noms techniques en motifs compréhensibles par le métier.
# Les scores dérivés (r_score, f_score, m_score, rfm_score) sont exclus :
# ils redisent la même chose que recency/frequency/monetary, les garder
# créerait une fausse impression de "6 causes différentes" alors que 3
# d'entre elles sont juste une reformulation des 3 autres.
LABELS = {
    "recency": "Temps écoulé depuis le dernier achat",
    "frequency": "Fréquence d'achat",
    "monetary": "Montant total dépensé",
    "nb_tickets": "Nombre de tickets support ouverts",
    "low_satisfaction": "Insatisfaction signalée au support",
    "consent_email": "A donné son consentement email",
    "nb_sends": "Nombre de campagnes déjà reçues",
    "ever_opened": "A déjà ouvert un email de campagne",
    "ever_converted": "A déjà acheté suite à une campagne",
    "loyalty_tier_Gold": "Palier fidélité : Gold",
    "loyalty_tier_Silver": "Palier fidélité : Silver",
    "loyalty_tier_aucun": "N'est pas inscrit au programme fidélité",
    "preferred_channel_none": "N'a pas de canal de contact préféré",
    "preferred_channel_postal": "Préfère le contact postal",
    "preferred_channel_sms": "Préfère le contact SMS",
}
EXCLUS = ["r_score", "f_score", "m_score", "rfm_score"]

df = pandas_gbq.read_gbq(
    f"SELECT * FROM `{PROJECT_ID}.lumievre_marts.churn_features`", project_id=PROJECT_ID
)
df["monetary"] = df["monetary"].astype("float64")
df_encoded = pd.get_dummies(df, columns=["loyalty_tier", "preferred_channel"], drop_first=True)
for col in ["low_satisfaction", "consent_email", "ever_opened", "ever_converted", "churned"]:
    df_encoded[col] = df_encoded[col].astype(bool).astype(int)

feature_cols = [c for c in df_encoded.columns if c not in ["customer_id", "churned"] + EXCLUS]
X = df_encoded[feature_cols]
y = df_encoded["churned"]

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

model = LogisticRegression(max_iter=1000, random_state=42)
model.fit(X_scaled, y)

importance = pd.DataFrame({
    "feature": feature_cols,
    "coefficient": model.coef_[0],
})
importance["motif"] = importance["feature"].map(LABELS).fillna(importance["feature"])
importance["direction"] = importance["coefficient"].apply(lambda c: "augmente" if c > 0 else "diminue")
importance["poids"] = importance["coefficient"].abs()
importance = importance.sort_values("poids", ascending=False).head(8)

importance.to_csv(OUT_DIR / "feature_importance.csv", index=False)
print(importance[["motif", "direction", "coefficient"]].to_string(index=False))