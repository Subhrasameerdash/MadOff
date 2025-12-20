import os
import sys
import json
import logging
import argparse
import datetime
from typing import Dict, Any

# Google Cloud Imports
from google.cloud import bigquery
from google.api_core.exceptions import GoogleAPIError

# Import Agents
from agents.ingestion_agent import IngestionAgent
from agents.parsing_agent import ParsingAgent
from agents.anomaly_agent import AnomalyAgent
from agents.policy_agent import PolicyAgent
from agents.investigator_agent import InvestigatorAgent
from agents.email_agent import EmailAgent

# Force UTF-8 for Windows Console
sys.stdout.reconfigure(encoding='utf-8')

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("bikeshield_pipeline.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("BikeShieldOrchestrator")

class BikeShieldPipeline:
    def __init__(self):
        logger.info("Initializing BikeShield Agents...")
        self.ingest = IngestionAgent()
        self.parse = ParsingAgent()
        self.anomaly = AnomalyAgent()
        self.policy = PolicyAgent()
        self.investigator = InvestigatorAgent()
        self.email = EmailAgent()
        
        # BigQuery Setup
        self.project_id = os.getenv("GCP_PROJECT_ID")
        self.bq_client = None
        self.dataset_id = "bikeshield_analytics"
        self.table_id = "claims_log"
        
        if self.project_id:
            try:
                self.bq_client = bigquery.Client(project=self.project_id)
                logger.info(f"Connected to BigQuery: {self.project_id}")
            except Exception as e:
                logger.warning(f"BigQuery Connection Failed: {e}")
        else:
            logger.warning("GCP_PROJECT_ID missing. BigQuery logging disabled.")

    def run(self, image_path: str) -> Dict[str, Any]:
        """
        Executes the full claims processing pipeline.
        """
        if not os.path.exists(image_path):
            error_msg = f"File not found: {image_path}"
            logger.error(error_msg)
            return {"error": error_msg}

        pipeline_result = {"input_file": image_path, "timestamp": datetime.datetime.now().isoformat()}

        try:
            # --- Step 1: Ingestion & Normalization ---
            logger.info("=== STEP 1: INGESTION ===")
            ingestion_result = self.ingest.run(image_path)
            pipeline_result["ingestion"] = ingestion_result
            
            if ingestion_result.get("status") != "Accepted":
                logger.error(f"Image Rejected: {ingestion_result.get('reason', 'Unknown error')}")
                return pipeline_result

            # --- Step 2: Document Parsing ---
            logger.info("=== STEP 2: PARSING ===")
            parsing_result = self.parse.parse_bill(image_path)
            pipeline_result["parsing"] = parsing_result
            
            if "error" in parsing_result:
                logger.error(f"Parsing Failed: {parsing_result['error']}")
                return pipeline_result

            # --- Step 3: Anomaly Detection (Fraud Check) ---
            logger.info("=== STEP 3: ANOMALY DETECTION ===")
            audit_result = self.anomaly.verify_prices(parsing_result)
            pipeline_result["audit"] = audit_result
            
            if "error" in audit_result:
                logger.error(f"Anomaly Check Failed: {audit_result['error']}")
                return pipeline_result

            # --- Step 4: Policy & Rules (Payout Calc) ---
            logger.info("=== STEP 4: POLICY RULES ===")
            payout_result = self.policy.calculate_payout(audit_result)
            pipeline_result["payout"] = payout_result

            # --- Step 5: Investigator Copilot (Report) ---
            logger.info("=== STEP 5: INVESTIGATOR REPORT ===")
            investigation_result = self.investigator.generate_investigation_report(audit_result, payout_result)
            pipeline_result["investigation"] = investigation_result

            logger.info("=== PIPELINE COMPLETE ===")
            
            # --- Step 6: Logging to BigQuery ---
            self.log_to_bigquery(pipeline_result)
            
            return pipeline_result

        except Exception as e:
            logger.critical(f"Pipeline crashed: {e}", exc_info=True)
            return {"error": str(e)}

    def log_to_bigquery(self, result: Dict[str, Any]):
        """Streams the structured result to BigQuery."""
        if not self.bq_client:
            logger.info("Skipping BigQuery logging (No Client).")
            return

        try:
            # Extract key metrics for structured columns
            bike_model = result.get("parsing", {}).get("bike_model", "Unknown")
            total_claimed = result.get("payout", {}).get("summary", {}).get("total_claimed_amount", 0.0)
            # KEY FIX: output key is 'final_payable_amount', not 'total_payable_amount'
            total_payable = result.get("payout", {}).get("summary", {}).get("final_payable_amount", 0.0)
            verdict = result.get("investigation", {}).get("final_recommendation", "REVIEW")
            
            # Prepare row
            row = {
                "timestamp": datetime.datetime.now().isoformat(),
                "bike_model": bike_model,
                "total_claimed": float(total_claimed),
                "total_payable": float(total_payable),
                "verdict": verdict,
                "full_json": json.dumps(result) # Store full blob for deep debugging
            }
            
            table_ref = f"{self.project_id}.{self.dataset_id}.{self.table_id}"
            
            # Note: In production, ensure Dataset/Table exists. 
            # consistently creating datasets in code can be slow/risky, better to use Terraform.
            # For this pilot, we just try to insert.
            
            errors = self.bq_client.insert_rows_json(table_ref, [row])
            
            if errors:
                logger.error(f"BigQuery Insert Errors: {errors}")
            else:
                logger.info(f"Successfully logged claim to {table_ref}")

        except Exception as e:
            logger.error(f"Failed to log to BigQuery: {e}")

def main():
    parser = argparse.ArgumentParser(description="BikeShield Claims Processing Pipeline")
    parser.add_argument("image_path", help="Path to the bill image file")
    args = parser.parse_args()

    orchestrator = BikeShieldPipeline()
    result = orchestrator.run(args.image_path)

    # Save full run artifact
    output_filename = "full_pipeline_output.json"
    with open(output_filename, "w", encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    
    logger.info(f"Full pipeline output saved to {output_filename}")
    
    # Print Final Verdict
    if "investigation" in result and "final_recommendation" in result["investigation"]:
        print("\n" + "="*40)
        print(f"FINAL VERDICT: {result['investigation']['final_recommendation']}")
        print("="*40 + "\n")

if __name__ == "__main__":
    main()
