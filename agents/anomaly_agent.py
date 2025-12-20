from google import genai
from google.genai import types
import json
import logging
import os
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("AnomalyAgent")

class AnomalyAgent:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            logger.warning("GOOGLE_API_KEY not found.")
        
        # Initialize Google GenAI Client (new SDK pattern)
        self.client = genai.Client(api_key=self.api_key)
        
        # Define Google Search Tool for Grounding
        self.grounding_tool = types.Tool(
            google_search=types.GoogleSearch()
        )

    def verify_prices(self, extracted_data):
        """
        Takes the JSON output from Agent 2 and verifies prices using Google Search.
        """
        bike_model = extracted_data.get("bike_model", "Unknown Bike")
        line_items = extracted_data.get("line_items", [])
        
        logger.info(f"Starting Anomaly Detection for {bike_model}...")
        
        parts_to_check = [item for item in line_items if item.get("type") == "Part"]
        
        if not parts_to_check:
            return {"status": "Skipped", "reason": "No parts to verify"}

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
        
        try:
            logger.info("Querying Gemini with Google Search grounding...")
            
            config = types.GenerateContentConfig(
                tools=[self.grounding_tool]
            )
            
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=config,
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
            
            # Extract grounding metadata if available
            metadata = {}
            if hasattr(response, 'candidates') and response.candidates:
                candidate = response.candidates[0]
                if hasattr(candidate, 'grounding_metadata'):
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
    print("Anomaly Agent (Google Search) Initialized.")
