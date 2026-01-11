import os
import google.adk
from google.adk import Agent
from PIL import Image
import logging
import json
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("IngestionAgent")

class IngestionAgent:
    def __init__(self):
        try:
            # Initialize the ADK Agent for Vision
            self.agent = Agent(
                model="gemini-2.0-flash-exp",
                instruction="You are a Technical Image Quality Analyst. Your job is to strictly reject low-quality images."
            )
            logger.info("Google ADK Ingestion Agent initialized.")
        except Exception as e:
            logger.error(f"Failed to init Google ADK Agent: {e}")
            self.agent = None

    def assess_quality(self, image_path):
        """
        Analyzes the image for quality issues (blur, low resolution) using Gemini.
        Returns a dictionary with status and metrics.
        """
        try:
            if not os.path.exists(image_path):
                return {"status": "Error", "message": "File not found"}

            if not self.agent:
                logger.warning("Agent not initialized. Falling back to basic check.")
                return {"status": "Accepted", "reason": "Agent unavailable, skipping check."}

            logger.info(f"Analyzing image quality for: {image_path}")
            
            try:
                img = Image.open(image_path)
            except Exception as img_err:
                 return {"status": "Error", "message": f"Invalid image: {img_err}"}

            prompt = """
            Analyze this image for technical quality issues that would prevent OCR extraction.
            Check for:
            1. Severe Blurriness (Text is unreadable)
            2. Low Lighting / Darkness (Content is not visible)
            3. Glare / Reflections (Blocking text)
            
            Ignore minor issues. Only reject if the document is NOT readable.
            
            Output a JSON object:
            {
                "status": "Accepted" or "Low Quality",
                "reason": "Explanation if rejected, or 'OK' if accepted",
                "metrics": {
                    "readability_score": (0 to 10),
                    "blur_score": (0 to 10, where 10 is very crisp)
                }
            }
            """
            
            response = self.agent.generate_response([prompt, img])
            
            # Clean and parse JSON
            text = response.text.replace("```json", "").replace("```", "").strip()
            result = json.loads(text)
            
            # Enrich with file info
            result["path"] = image_path
            
            return result

        except Exception as e:
            logger.error(f"Error processing image: {e}")
            return {"status": "Error", "ymessage": str(e)}

    def run(self, file_path):
        logger.info(f"Ingesting file: {file_path}")
        result = self.assess_quality(file_path)
        logger.info(f"Assessment Result: {result.get('status')}")
        return result

if __name__ == "__main__":
    # Test execution
    agent = IngestionAgent()
    if agent.agent:
        print("Ingestion Agent Ready (ADK Powered).")
    else:
        print("Ingestion Agent Offline.")
