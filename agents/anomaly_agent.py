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
            others = [item for item in line_items if item.get("type") != "Part"]
            
            # Prepare "others" (Labor, etc.) as already verified/skipped
            other_items_audit = []
            for item in others:
                other_items_audit.append({
                    "item_name": item.get("item_name"),
                    "claimed_price": item.get("unit_price"),
                    "market_price": item.get("unit_price"), # Assume valid
                    "source_url": "N/A (Non-Part)",
                    "inflation_pct": 0.0,
                    "status": "Verified",
                    "reasoning": f"Item type '{item.get('type')}' skipped for market price check."
                })

            # FALLBACK: If strict filtering returns nothing AND we have no others, check everything!
            # But if we have others (Labor), we might just verify 0 parts. 
            # If parts list is empty but others exist, we proceed with empty parts list.
            if not parts_to_check and not others and line_items:
                 # If everything was filtered out somehow (shouldn't happen with the logic above), fallback to all
                 parts_to_check = line_items

            if not parts_to_check and not other_items_audit:
                logger.warning("Skipped: No items to verify.")
                return {"status": "Skipped", "reason": "No items to verify", "audit_report": []}
            
            # If no parts to check (but we have others), return early with just others
            if not parts_to_check:
                 return {
                    "bike_model": bike_model,
                    "audit_report": other_items_audit,
                    "grounding_metadata": {}
                }

            parts_list_str = json.dumps(parts_to_check, indent=2)
    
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

            # Combine verified parts with non-part items (Labor, etc.)
            full_audit_report = audit_report + other_items_audit
            
            logger.info(f"Anomaly detection complete. Parts verified: {len(audit_report)}, Others: {len(other_items_audit)}")
    
            return {
                "bike_model": bike_model,
                "audit_report": full_audit_report,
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
