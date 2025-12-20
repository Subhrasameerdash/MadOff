import os
import vertexai
from vertexai.generative_models import GenerativeModel, Part
import json
import logging
from PIL import Image
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("ParsingAgent")

class ParsingAgent:
    def __init__(self, project_id=None, location=None):
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID")
        self.location = location or os.getenv("GCP_LOCATION", "us-central1")
        
        if not self.project_id:
            logger.warning("GCP_PROJECT_ID not found in environment. Vertex AI Init might fail.")
            # For local testing without Vertex, we might want to keep the old path?
            # But the goal is migration. We will enforce Vertex.
        
        try:
            vertexai.init(project=self.project_id, location=self.location)
            self.model = GenerativeModel("gemini-2.0-flash-exp")
            logger.info(f"Initialized Vertex AI with Project: {self.project_id}, Loc: {self.location}")
        except Exception as e:
            logger.error(f"Failed to initialize Vertex AI: {e}")
            self.model = None

    def parse_bill(self, image_path):
        """
        Sends the image to Gemini (Vertex AI) to extract structured data.
        Returns a JSON object with Bike Model, Date, and Line Items.
        """
        try:
            if not self.model:
                return {"error": "Vertex AI Model not initialized. Check GCP_PROJECT_ID."}

            if not os.path.exists(image_path):
                return {"error": "File not found"}
            
            logger.info(f"Parsing bill: {image_path}")
            
            # Determine mime_type
            ext = os.path.splitext(image_path)[1].lower()
            mime_type = "image/png" if ext == ".png" else "image/jpeg"
            
            # Read file bytes for Vertex AI Part
            with open(image_path, "rb") as f:
                image_bytes = f.read()
                
            image_part = Part.from_data(data=image_bytes, mime_type=mime_type)
            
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
            
            response = self.model.generate_content([prompt, image_part])
            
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
    agent = ParsingAgent()
    if agent.model:
        print("Vertex AI Parsing Agent Initialized Successfully.")
    else:
        print("Using Mock/Offline Mode due to missing config.")
