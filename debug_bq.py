from google.cloud import bigquery
import os
import json
from dotenv import load_dotenv

load_dotenv()

client = bigquery.Client(project=os.getenv('GCP_PROJECT_ID'))
query = 'SELECT full_json FROM bikeshield_analytics.claims_log ORDER BY timestamp DESC LIMIT 1'
results = list(client.query(query))

if results:
    data = json.loads(results[0].full_json)
    with open('debug_log.txt', 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    print("Log saved to debug_log.txt")
else:
    print("No logs found.")
