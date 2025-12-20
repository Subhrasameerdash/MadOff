import vertexai
from vertexai.generative_models import GenerativeModel
import json
import logging
import os
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("InvestigatorAgent")

class InvestigatorAgent:
    def __init__(self, project_id=None, location=None):
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID")
        self.location = location or os.getenv("GCP_LOCATION", "us-central1")
        
        if not self.project_id:
            logger.warning("GCP_PROJECT_ID not found.")
            # We allow it to fail later or handle gracefully
        
        try:
            vertexai.init(project=self.project_id, location=self.location)
            # Using Gemini 2.5 Flash for fast summarization
            self.model = GenerativeModel('gemini-2.5-flash')
            logger.info("Vertex AI Investigator Agent initialized.")
        except Exception as e:
            logger.error(f"Failed to init Vertex AI: {e}")
            self.model = None

    def generate_investigation_report(self, audit_data, payout_data):
        """
        Synthesizes the Audit Report (Agent 3) and Payout Calculation (Agent 4)
        into a cohesive narrative for the Claims Officer.
        """
        try:
            if not self.model:
                return {"error": "Vertex AI Model not initialized."}
                
            bike_model = audit_data.get("bike_model", "Unknown")
            
            logger.info(f"Generating investigation report for {bike_model}...")
            
            # Prepare context for the LLM
            audit_summary = json.dumps(audit_data.get("audit_report", []), indent=2)
            payout_summary = json.dumps(payout_data.get("summary", {}), indent=2)
            payout_breakdown = json.dumps(payout_data.get("payout_breakdown", []), indent=2)
            
            prompt = f"""
            You are a Senior Insurance Investigator (Copilot) for BikeShield.
            Your job is to review the automated findings and write a final assessment for the Human Claims Officer.
            
            Risk Analysis Data:
            1. Anomaly Audit (Fraud Detection):
            {audit_summary}
            
            2. Policy Calculation (Financials):
            - Breakdown: {payout_breakdown}
            - Final Summary: {payout_summary}
            
            Task:
            Write a professional "Claims Investigation Report" in Markdown format.
            
            Rules for Recommendation:
            - If NO anomalies (Verified): Recommend "APPROVE SETTLEMENT".
            - If Minor Inflation (< 20%): Recommend "APPROVE PARTIAL SETTLEMENT" (We pay the verified amount).
            - If MAJOR Inflation (> 50%) or Tampering: Recommend "FLAG FOR FRAUD" or "REJECT CLAIM".
            
            Structure:
            1. **Executive Summary**: One sentence verdict.
            2. **Key Findings**: Highlight inflated parts.
            3. **Policy Application**: Confirm depreciation.
            4. **Financial Recommendation**: Original vs Payable vs Savings.
            5. **Final Recommendation**: One of the statuses above.
            
            Tone: Professional, Objective, Fact-based.
            """
            
            response = self.model.generate_content(prompt)
            report_text = response.text
            
            logger.info("Investigation report generated successfully.")
            
            return {
                "bike_model": bike_model,
                "investigation_report": report_text,
                "final_recommendation": self._extract_recommendation(report_text)
            }

        except Exception as e:
            logger.error(f"Error generating report: {e}")
            return {"error": str(e)}

    def _extract_recommendation(self, text):
        """Simple helper to extract the final verdict."""
        upper_text = text.upper()
        if "REJECT" in upper_text or "FRAUD" in upper_text:
            return "REJECT / FRAUD"
        elif "PARTIAL" in upper_text:
            return "PARTIAL APPROVE"
        elif "APPROVE" in upper_text:
            return "APPROVE"
        elif "INVESTIGATE" in upper_text:
            return "INVESTIGATE"
        return "REVIEW"

if __name__ == "__main__":
    agent = InvestigatorAgent()
    if agent.model:
        print("Vertex AI Investigator Copilot Initialized.")
    else:
        print("Using Mock/Offline Mode.")
