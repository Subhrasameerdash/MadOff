from agents.ingestion_agent import IngestionAgent
from PIL import Image, ImageDraw, ImageFont
import os

def create_synthetic_image(filename, size, color, text=None):
    img = Image.new('RGB', size, color=color)
    if text:
        d = ImageDraw.Draw(img)
        # simplistic text drawing
        d.text((10, 10), text, fill=(0,0,0))
    img.save(filename)
    return filename

def test_agent():
    print("--- Starting Ingestion Agent Test ---")
    agent = IngestionAgent()

    # 1. Create a "Good" Image (High Res, Bright)
    good_img_path = create_synthetic_image("test_good.jpg", (1024, 768), (255, 255, 255), "Bill #123\nTotal: 500")
    print(f"\nTesting Good Image: {good_img_path}")
    result_good = agent.run(good_img_path)
    print(f"Result: {result_good}")
    assert result_good['status'] == "Accepted", f"Expected Accepted, got {result_good['status']}"

    # 2. Create a "Low Res" Image
    low_res_path = create_synthetic_image("test_low_res.jpg", (400, 300), (200, 200, 200), "Small Bill")
    print(f"\nTesting Low Res Image: {low_res_path}")
    result_low = agent.run(low_res_path)
    print(f"Result: {result_low}")
    assert result_low['status'] == "Low Quality" and result_low['reason'] == "Resolution too low", "Failed low res check"

    # 3. Create a "Dark" Image (High Res but Black)
    dark_path = create_synthetic_image("test_dark.jpg", (1024, 768), (0, 0, 0), "Dark Bill")
    print(f"\nTesting Dark Image: {dark_path}")
    result_dark = agent.run(dark_path)
    print(f"Result: {result_dark}")
    assert result_dark['status'] == "Low Quality" and result_dark['reason'] == "Image too dark", "Failed dark check"

    print("\n--- All Tests Passed Successfully! ---")

    # Cleanup
    for p in [good_img_path, low_res_path, dark_path]:
        if os.path.exists(p):
            os.remove(p)

if __name__ == "__main__":
    test_agent()
