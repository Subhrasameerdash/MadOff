import os
import glob
from agents.ingestion_agent import IngestionAgent

def test_user_images():
    image_dir = r"d:\Madoff\Sample Images"
    # Get all image files
    extensions = ['*.png', '*.jpg', '*.jpeg']
    image_files = []
    for ext in extensions:
        image_files.extend(glob.glob(os.path.join(image_dir, ext)))
    
    if not image_files:
        print("No images found in directory.")
        return

    agent = IngestionAgent()
    
    report_lines = []
    report_lines.append(f"Found {len(image_files)} images. Analyzing...\n")
    report_lines.append(f"{'Filename':<50} | {'Status':<15} | {'Reason/Metrics'}")
    report_lines.append("-" * 100)

    for img_path in image_files:
        filename = os.path.basename(img_path)
        result = agent.run(img_path)
        
        status = result.get('status', 'Unknown')
        details = ""
        if status == "Accepted":
            metrics = result.get('metrics', {})
            details = f"Res: {metrics.get('resolution')}, Bright: {metrics.get('brightness'):.1f}"
        else:
            details = result.get('reason', 'N/A')
            
        report_lines.append(f"{filename:<50} | {status:<15} | {details}")
    
    with open("verification_report.md", "w") as f:
        f.write("\n".join(report_lines))
    
    print("Report written to verification_report.md")

if __name__ == "__main__":
    test_user_images()
