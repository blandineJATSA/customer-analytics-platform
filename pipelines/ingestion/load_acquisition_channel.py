from pathlib import Path
import subprocess

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BUCKET = "lumievre-raw-starlit-gift-504722-c7"
PROJECT_ID = "starlit-gift-504722-c7"

local_path = PROJECT_ROOT / "data" / "generated" / "customer_acquisition.parquet"
gcs_uri = f"gs://{BUCKET}/raw/crm/customer_acquisition.parquet"
bq_table = f"{PROJECT_ID}:lumievre_raw.customer_acquisition"

subprocess.run(f'gcloud storage cp "{local_path}" "{gcs_uri}"', shell=True, check=True)
subprocess.run(f'bq load --source_format=PARQUET --replace {bq_table} "{gcs_uri}"', shell=True, check=True)
print("OK ->", bq_table)