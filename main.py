import os
import sys
import json
import logging
import argparse
from typing import Dict, Any

# Import Agents
from agents.ingestion_agent import IngestionAgent
from agents.parsing_agent import ParsingAgent
from agents.anomaly_agent import AnomalyAgent
from agents.policy_agent import PolicyAgent
from agents.investigator_agent import InvestigatorAgent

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

    def run(self, image_path: str) -> Dict[str, Any]:
        """
        Executes the full claims processing pipeline.
        """
        if not os.path.exists(image_path):
            error_msg = f"File not found: {image_path}"
            logger.error(error_msg)
            return {"error": error_msg}

        pipeline_result = {"input_file": image_path}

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
            return pipeline_result

        except Exception as e:
            logger.critical(f"Pipeline crashed: {e}", exc_info=True)
            return {"error": str(e)}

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
