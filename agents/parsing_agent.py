import os
import google.adk
from google.adk import Agent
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
        
        try:
            # Initialize the ADK Agent
            self.agent = Agent(
                name="parser",
                model="gemini-2.0-flash-exp",
                instruction="You are an expert OCR specialist for bike repair insurance claims."
            )
            logger.info("Google ADK Parsing Agent initialized.")
        except Exception as e:
            logger.error(f"Failed to initialize Google ADK Agent: {e}")
            self.agent = None

    def parse_bill(self, image_path):
        """
        Sends the image to Agent to extract structured data.
        Returns a JSON object with Bike Model, Date, and Line Items.
        """
        try:
            if not self.agent:
                return {"error": "Google ADK Agent not initialized."}

            if not os.path.exists(image_path):
                return {"error": "File not found"}
            
            logger.info(f"Parsing bill: {image_path}")
            
            # With ADK (and underlying genai SDKs), we can often pass the PIL image directly
            # or the path if the library supports it. To be safe/standard with PIL:
            try:
                img = Image.open(image_path)
            except Exception as img_err:
                 return {"error": f"Failed to load image: {img_err}"}

            
            prompt = """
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
            
            # Passing text and image to generate_response
            # ADK usually accepts a list of content parts
            response = self.agent.generate_response([prompt, img])
            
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
    if agent.agent:
        print("Google ADK Parsing Agent Initialized Successfully.")
    else:
        print("Using Mock/Offline Mode due to missing config.")
