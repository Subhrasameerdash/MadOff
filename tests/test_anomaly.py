from agents.anomaly_agent import AnomalyAgent
import json
import os

def test_anomaly():
    # Load the cached parsing result from Agent 2 (to simulate the pipeline)
    input_file = "parsing_result.json"
    if not os.path.exists(input_file):
        print(f"Error: {input_file} not found. Please run Agent 2 test first.")
        return

    with open("debug_log.txt", "w") as log:
        log.write("Starting test_anomaly...\n")
        
        with open(input_file, "r") as f:
            parsing_data = json.load(f)
        
        log.write(f"Loaded data for: {parsing_data.get('bike_model')}\n")
        print(f"--- Testing Anomaly Agent with data for: {parsing_data.get('bike_model')} ---")

        try:
            agent = AnomalyAgent()
            log.write("Agent initialized.\n")
            
            result = agent.verify_prices(parsing_data)
            log.write(f"Verification call complete. Result keys: {list(result.keys())}\n")
            
            if "error" in result:
                log.write(f"Result contained error: {result['error']}\n")
                print(f"\n[FAIL] Error: {result['error']}")
            else:
                log.write("Success. Writing report.\n")
                print("\n--- Audit Report (JSON) ---")
                report = result.get('audit_report', [])
                print(json.dumps(report, indent=2))
                
                # Save for Agent 4
                with open("audit_result.json", "w") as f:
                    json.dump(result, f, indent=2)
                print("\nSaved audit report to 'audit_result.json'")
                log.write("Written audit_result.json\n")
        except Exception as e:
            log.write(f"CRITICAL EXCEPTION: {e}\n")
            raise e

if __name__ == "__main__":
    test_anomaly()
