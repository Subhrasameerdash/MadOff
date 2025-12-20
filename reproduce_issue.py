from main import BikeShieldPipeline
import os
import json
from dotenv import load_dotenv

load_dotenv()

# Path to the user's uploaded image (Artifact)
IMAGE_PATH = "C:/Users/Akhil/.gemini/antigravity/brain/e2608ae6-0d98-4fed-88c9-f5d32b61f6e8/uploaded_image_1766236109897.png"

def test_pipeline():
    if not os.path.exists(IMAGE_PATH):
        print(f"Error: Image not found at {IMAGE_PATH}")
        return

    print("Initializing Pipeline...")
    pipeline = BikeShieldPipeline()

    print(f"1. Ingesting {IMAGE_PATH}...")
    ingest_res = pipeline.ingest.run(IMAGE_PATH)
    print(f"Ingest Status: {ingest_res.get('status')}")
    if ingest_res.get('status') != 'Accepted':
        print(f"Ingestion Failed (WARNING): {ingest_res}")
        # Force continue for debugging purposes
        # return

    print("2. Parsing Bill...")
    parse_path = ingest_res.get('path', IMAGE_PATH)
    parse_res = pipeline.parse.parse_bill(parse_path)
    print("--- PARSED ITEMS ---")
    print(json.dumps(parse_res.get('line_items', []), indent=2))
    
    if not parse_res.get('line_items'):
        print("Parsing returned NO items.")
        return

    print("3. Running Anomaly Detection...")
    audit_res = pipeline.anomaly.verify_prices(parse_res)
    print("--- AUDIT RESULT ---")
    print(json.dumps(audit_res, indent=2))

    print("4. Calculating Payout...")
    payout_res = pipeline.policy.calculate_payout(audit_res)
    print("--- PAYOUT RESULT ---")
    print(json.dumps(payout_res.get('summary', {}), indent=2))

if __name__ == "__main__":
    test_pipeline()
