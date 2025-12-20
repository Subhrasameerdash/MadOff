from agents.parsing_agent import ParsingAgent
import os
import glob
import json

def test_parsing():
    # Find the WhatsApp image as a good real-world test case
    search_pattern = r"d:\Madoff\Sample Images\WhatsApp*.jpeg"
    files = glob.glob(search_pattern)
    
    if not files:
        print("Test image not found.")
        return

    test_image = files[0]
    print(f"--- Testing Parsing Agent with: {os.path.basename(test_image)} ---")

    # Initialize Agent (Assumes GOOGLE_API_KEY is in env)
    agent = ParsingAgent()
    
    result = agent.parse_bill(test_image)
    
    print("Saving result to parsing_result.json...")
    with open("parsing_result.json", "w") as f:
        json.dump(result, f, indent=2)
    
    print("\n--- Extracted Data (Saved to file) ---")
    
    # Validation
    if "error" in result:
        print(f"\n[FAIL] Parsing failed: {result['error']}")
    elif "line_items" in result:
        print(f"\n[PASS] Successfully extracted {len(result['line_items'])} line items.")
    else:
        print("\n[WARN] JSON structure unexpected.")

if __name__ == "__main__":
    test_parsing()
