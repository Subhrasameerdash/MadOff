from google.cloud import bigquery
from google.api_core.exceptions import NotFound
import os
from dotenv import load_dotenv

load_dotenv()

def setup_bigquery():
    project_id = os.getenv("GCP_PROJECT_ID")
    if not project_id:
        print("Error: GCP_PROJECT_ID not found in .env")
        return

    client = bigquery.Client(project=project_id)
    dataset_id = "bikeshield_analytics"
    table_id = "claims_log"
    
    # 1. Create Dataset
    dataset_ref = f"{project_id}.{dataset_id}"
    try:
        client.get_dataset(dataset_ref)
        print(f"Dataset {dataset_id} already exists.")
    except NotFound:
        dataset = bigquery.Dataset(dataset_ref)
        dataset.location = os.getenv("GCP_LOCATION", "us-central1")
        client.create_dataset(dataset)
        print(f"Created dataset {dataset_id}")

    # 2. Create Table
    table_ref = f"{dataset_ref}.{table_id}"
    schema = [
        bigquery.SchemaField("timestamp", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("bike_model", "STRING", mode="NULLABLE"),
        bigquery.SchemaField("total_claimed", "FLOAT", mode="NULLABLE"),
        bigquery.SchemaField("total_payable", "FLOAT", mode="NULLABLE"),
        bigquery.SchemaField("verdict", "STRING", mode="NULLABLE"),
        bigquery.SchemaField("full_json", "STRING", mode="NULLABLE"), 
    ]
    
    try:
        client.get_table(table_ref)
        print(f"Table {table_id} already exists.")
    except NotFound:
        table = bigquery.Table(table_ref, schema=schema)
        client.create_table(table)
        print(f"Created table {table_id}")

if __name__ == "__main__":
    setup_bigquery()
