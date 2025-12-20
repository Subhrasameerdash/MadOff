import os
from PIL import Image, ImageStat
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("IngestionAgent")

class IngestionAgent:
    def __init__(self):
        self.quality_threshold = 20.0 # Arbitrary threshold for variance (sharpness proxy)
        self.min_resolution = (800, 600)

    def assess_quality(self, image_path):
        """
        Analyzes the image for quality issues (blur, low resolution).
        Returns a dictionary with status and metrics.
        """
        try:
            if not os.path.exists(image_path):
                return {"status": "Error", "message": "File not found"}

            with Image.open(image_path) as img:
                # Convert to grayscale for analysis
                gray_img = img.convert('L')
                
                # Check resolution
                width, height = img.size
                if width < self.min_resolution[0] or height < self.min_resolution[1]:
                    return {
                        "status": "Low Quality",
                        "reason": "Resolution too low",
                        "metrics": {"resolution": (width, height)}
                    }

                # Check for blurriness using variance of Laplacian (approximated via standard deviation of edges if cv2 is missing, 
                # but simple brightness variance is a poor proxy. 
                # Better pure PIL approach: Calculate std dev of image content. 
                # For a bill (text), high, sharp contrast is expected. Low std dev implies flat/blurry/dark.)
                stat = ImageStat.Stat(gray_img)
                variance = stat.stddev[0]
                
                # Check brightness
                mean_brightness = stat.mean[0]
                if mean_brightness < 40: # Too dark
                     return {
                        "status": "Low Quality",
                        "reason": "Image too dark",
                        "metrics": {"brightness": mean_brightness}
                    }

                # Note: A robust 'blur' check usually needs OpenCV's Laplacian. 
                # For this MVP, we pass if it's bright enough and high-res, 
                # but in production we'd use Vertex AI or OpenCV.
                
                return {
                    "status": "Accepted",
                    "file_type": img.format,
                    "metrics": {
                        "resolution": (width, height),
                        "brightness": mean_brightness
                    },
                    "path": image_path
                }

        except Exception as e:
            logger.error(f"Error processing image: {e}")
            return {"status": "Error", "message": str(e)}

    def run(self, file_path):
        logger.info(f"Ingesting file: {file_path}")
        result = self.assess_quality(file_path)
        logger.info(f"Assessment Result: {result['status']}")
        return result

if __name__ == "__main__":
    # Test execution
    agent = IngestionAgent()
    
    # We will run this on generated images later
    print("Ingestion Agent Initialized. Ready to process.")
