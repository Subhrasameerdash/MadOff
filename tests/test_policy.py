from agents.policy_agent import PolicyAgent
import json
import os

def test_policy():
    # Load the audit result from Agent 3
    input_file = "audit_result.json"
    if not os.path.exists(input_file):
        print(f"Error: {input_file} not found. Please run Agent 3 test first.")
        return

    with open(input_file, "r") as f:
        audit_data = json.load(f)
    
    print(f"--- Testing Policy Agent with audit data for: {audit_data.get('bike_model')} ---")

    agent = PolicyAgent(deductible=500)
    result = agent.calculate_payout(audit_data)
    
    print("\n--- Payout Breakdown ---")
    for item in result.get("payout_breakdown", []):
        print(f"  {item['item_name']}: Verified={item['verified_price']}, Dep={item['depreciation_rate']}, Payable={item['payable_after_dep']}")
    
    print("\n--- Summary ---")
    summary = result.get("summary", {})
    print(f"  Total Verified Value: INR {summary.get('total_verified_value')}")
    print(f"  Total Depreciation: INR {summary.get('total_depreciation')}")
    print(f"  Subtotal (After Dep): INR {summary.get('subtotal_after_depreciation')}")
    print(f"  Compulsory Deductible: INR {summary.get('compulsory_deductible')}")
    print(f"  ----------------------------------")
    print(f"  FINAL PAYABLE AMOUNT: INR {summary.get('final_payable_amount')}")
    
    # Save for Agent 5
    with open("payout_result.json", "w") as f:
        json.dump(result, f, indent=2)
    print("\nSaved payout result to 'payout_result.json'")

if __name__ == "__main__":
    test_policy()
