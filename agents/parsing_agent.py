import os
import google.generativeai as genai
import json
import logging
from PIL import Image
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("ParsingAgent")

class ParsingAgent:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            logger.warning("GOOGLE_API_KEY not found. Please set it in your environment or pass it to the constructor.")
        else:
            genai.configure(api_key=self.api_key)
            
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')

    def parse_bill(self, image_path):
        """
        Sends the image to Gemini 1.5 Pro to extract structured data.
        Returns a JSON object with Bike Model, Date, and Line Items.
        """
        try:
            if not os.path.exists(image_path):
                return {"error": "File not found"}
            
            logger.info(f"Parsing bill: {image_path}")
            img = Image.open(image_path)
            
            prompt = """
            You are an expert OCR specialist for bike repair insurance claims.
            Analyze this bike repair bill image and extract the following data in strict JSON format:
            
            1. "bike_model": The model of the bike (e.g., "Honda Activa 6G", "Royal Enfield Classic 350"). If not found, use "Unknown".
            2. "repair_date": The date of repair in YYYY-MM-DD format.
            3. "line_items": A list of all parts and labor charges. Each item should have:
                - "item_name": Name of the part or service.
                - "quantity": Number of units (default to 1 if not specified).
                - "unit_price": Price per unit (number only, no currency symbols).
                - "type": "Part" or "Labor".
                - "confidence": A score from 0.0 to 1.0 indicating how confident you are in reading this handwritten line.
            
            If the handwriting is ambiguous, provide your best guess and lower the confidence score.
            Output ONLY the valid JSON string. Do not use Markdown code blocks.
            """
            
            response = self.model.generate_content([prompt, img])
            
            # Clean up response if it contains markdown ticks
            raw_text = response.text.replace("```json", "").replace("```", "").strip()
            
            data = json.loads(raw_text)
            logger.info("Successfully extracted data from bill.")
            return data

        except Exception as e:
            logger.error(f"Error parsing bill: {e}")
            return {"error": str(e)}

if __name__ == "__main__":
    # Test stub
    print("Parsing Agent Initialized.")
