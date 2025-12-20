from agents.investigator_agent import InvestigatorAgent
import json
import os
import sys

# Force UTF-8 for Windows Console
sys.stdout.reconfigure(encoding='utf-8')

def test_investigator():
    # Load outputs from previous agents
    audit_file = "audit_result.json"
    payout_file = "payout_result.json"
    
    if not os.path.exists(audit_file) or not os.path.exists(payout_file):
        print("Error: Previous agent outputs (audit_result.json, payout_result.json) not found.")
        return

    with open(audit_file, "r") as f:
        audit_data = json.load(f)
        
    with open(payout_file, "r") as f:
        payout_data = json.load(f)
    
    print(f"--- Testing Investigator Copilot for: {audit_data.get('bike_model')} ---")

    with open("debug_investigator.txt", "w", encoding='utf-8') as log:
        log.write("Initialized.\n")
        try:
            agent = InvestigatorAgent()
            log.write("Agent instance created.\n")
            result = agent.generate_investigation_report(audit_data, payout_data)
            log.write(f"Generation result keys: {list(result.keys())}\n")
            
            if "error" in result:
                print(f"Error: {result['error']}")
                log.write(f"Error: {result['error']}\n")
            else:
                print("\n=== FINAL INVESTIGATION REPORT ===\n")
                print(result["investigation_report"])
                print("\n==================================")
                print(f"System Verdict: {result['final_recommendation']}")
                
                # Save final artifact
                with open("final_case_report.md", "w", encoding='utf-8') as f:
                    f.write(result["investigation_report"])
                print("\nReport saved to 'final_case_report.md'")
                log.write("Report saved.\n")
        except Exception as e:
            log.write(f"CRITICAL: {e}\n")
            print(f"CRITICAL: {e}")

if __name__ == "__main__":
    test_investigator()
