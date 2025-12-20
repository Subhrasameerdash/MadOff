import vertexai
from vertexai.generative_models import GenerativeModel, Tool, grounding
import json
import logging
import os
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("AnomalyAgent")

class AnomalyAgent:
    def __init__(self, project_id=None, location=None):
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID")
        self.location = location or os.getenv("GCP_LOCATION", "us-central1")
        
        if not self.project_id:
            logger.warning("GCP_PROJECT_ID not found.")
        
        try:
            vertexai.init(project=self.project_id, location=self.location)
            
            # Define Google Search Tool for Grounding (Vertex AI SDK)
            # WORKAROUND: Tool.from_google_search_retrieval creates "google_search_retrieval"
            # which gemini-2.5-flash rejects (wants "google_search").
            self.grounding_tool = Tool.from_dict({"google_search": {}})
            
            self.model = GenerativeModel("gemini-2.5-flash")
            logger.info("Vertex AI Anomaly Agent initialized.")
            
        except Exception as e:
            logger.error(f"Failed to init Vertex AI: {e}")
            self.model = None

    def verify_prices(self, extracted_data):
        """
        Takes the JSON output from Agent 2 and verifies prices using Google Search.
        """
        try:
            if not self.model:
                return {"error": "Vertex AI Model not initialized."}
                
            bike_model = extracted_data.get("bike_model", "Unknown Bike")
            line_items = extracted_data.get("line_items", [])
            
            logger.info(f"Starting Anomaly Detection for {bike_model}. Total Line Items: {len(line_items)}")
            
            parts_to_check = [item for item in line_items if item.get("type") == "Part"]
            
            # FALLBACK: If strict filtering returns nothing, check everything!
            if not parts_to_check and line_items:
                logger.warning("No items tagged as 'Part'. Falling back to auditing ALL line items.")
                parts_to_check = line_items
            
            if not parts_to_check:
                logger.warning("Skipped: No parts to verify (List empty).")
                return {"status": "Skipped", "reason": "No parts to verify", "audit_report": []}
    
            parts_list_str = json.dumps(parts_to_check, indent=2)
            
            prompt = f"""
            You are an Insurance Claims Auditor. Your goal is to detect fraud by verifying spare part prices against the live market.
            
            Context:
            Bike Model: {bike_model}
            Target Market: India (INR)
            
            Task:
            1. For each part in the list below, search Google to find the current MRP (Maximum Retail Price) or Online Price in India.
            2. Trust sources like: Amazon.in, SafexBikes, 99rpm, Flipkart, or e-auto.in.
            3. Compare the 'unit_price' in the bill (Claimed Price) vs. the 'Market Price' you found.
            4. Calculate the 'inflation_percentage': ((Claimed - Market) / Market) * 100.
            5. Flag as "Inflated" if inflation_percentage > 15.0 (Positive 15%). Otherwise "Verified".
            
            Input Data (Claimed Parts):
            {parts_list_str}
            
            Output:
            Return a strict JSON list of objects. Each object must have:
            - "item_name": Original name.
            - "claimed_price": Number.
            - "market_price": The price you found (Number).
            - "source_url": The URL where you found the price.
            - "inflation_pct": Number (e.g., 20.5).
            - "status": "Verified" or "Inflated".
            - "reasoning": Brief explanation (e.g. "Found on SafexBikes for 450").
            
            Provide ONLY the JSON output.
            """
            
            logger.info("Querying Gemini with Google Search grounding...")
            
            response = self.model.generate_content(
                prompt,
                tools=[self.grounding_tool]
            )
            
            # Clean response text
            raw_text = response.text.replace("```json", "").replace("```", "").strip()
            
            try:
                audit_report = json.loads(raw_text)
            except json.JSONDecodeError:
                logger.warning("JSON Decode Failed. Attempting soft cleanup.")
                import re
                json_match = re.search(r'\[.*\]', raw_text, re.DOTALL)
                if json_match:
                    audit_report = json.loads(json_match.group(0))
                else:
                    return {"error": "Failed to parse JSON response from Gemini", "raw": raw_text}
    
            logger.info("Anomaly detection with Google Search complete.")
            
            # Extract grounding metadata if available (Vertex SDK)
            metadata = {}
            if hasattr(response, 'candidates') and response.candidates:
                candidate = response.candidates[0]
                if hasattr(candidate, 'grounding_metadata'):
                    # Convert to string or dict representation as needed
                    metadata = str(candidate.grounding_metadata)
    
            return {
                "bike_model": bike_model,
                "audit_report": audit_report,
                "grounding_metadata": metadata
            }
    
        except Exception as e:
            logger.error(f"Error in anomaly detection: {e}")
            return {"error": str(e)}

if __name__ == "__main__":
    agent = AnomalyAgent()
    if agent.model:
        print("Vertex AI Anomaly Agent Initialized.")
    else:
        print("Using Mock/Offline Mode.")
