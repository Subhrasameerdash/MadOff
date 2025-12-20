import json
import logging
import os
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("PolicyAgent")

# India Motor Tariff Depreciation Rules
DEPRECIATION_RULES = {
    # Material Type: Depreciation Percentage
    "rubber": 0.50,
    "nylon": 0.50,
    "plastic": 0.50,
    "battery": 0.50,
    "fibre": 0.30,
    "glass": 0.00,
    "metal": 0.10,  # Age-based, default 10%
    "labor": 0.00,
    "default": 0.10 # Fallback
}

# Keywords to classify parts by material
MATERIAL_KEYWORDS = {
    "labor": ["labor", "service", "fitting", "repair", "charge", "machining", "alignment", "lathe"],
    "plastic": ["visor", "mudguard", "indicator", "cover", "panel", "fairing", "dashboard"],
    "glass": ["headlight", "taillight", "mirror glass", "windshield"],
    "rubber": ["tyre", "tire", "tube", "seal", "grommet", "bush"],
    "metal": ["fork", "handlebar", "rim", "spoke", "chain", "sprocket", "frame", "stand", "lever", "axle"],
    "fibre": ["seat", "body"],
    "battery": ["battery"],
}

class PolicyAgent:
    def __init__(self, deductible=500):
        self.deductible = deductible  # Standard compulsory deductible (INR)
    
    def classify_material(self, item_name):
        """Classifies item by material based on keywords."""
        item_lower = item_name.lower()
        for material, keywords in MATERIAL_KEYWORDS.items():
            for keyword in keywords:
                if keyword in item_lower:
                    return material
        return "default"

    def get_depreciation_rate(self, material_type):
        """Returns depreciation rate for a material type."""
        return DEPRECIATION_RULES.get(material_type, DEPRECIATION_RULES["default"])

    def calculate_payout(self, audit_result):
        """
        Takes the audit result from Agent 3 and calculates the final payable amount.
        Uses the MARKET PRICE (not claimed) for inflated items.
        """
        bike_model = audit_result.get("bike_model", "Unknown")
        audit_report = audit_result.get("audit_report", [])
        
        logger.info(f"Calculating payout for {bike_model}...")
        
        payout_details = []
        total_verified_amount = 0
        total_depreciation = 0
        
        for item in audit_report:
            item_name = item.get("item_name", "Unknown Part")
            claimed_price = item.get("claimed_price", 0)
            market_price = item.get("market_price", claimed_price)
            status = item.get("status", "Unknown")
            
            # Use Market Price if Inflated, else use Claimed
            base_price = market_price if status == "Inflated" else claimed_price
            
            # Classify material and get depreciation
            material = self.classify_material(item_name)
            depreciation_rate = self.get_depreciation_rate(material)
            depreciation_amount = base_price * depreciation_rate
            payable_amount = base_price - depreciation_amount
            
            total_verified_amount += base_price
            total_depreciation += depreciation_amount
            
            payout_details.append({
                "item_name": item_name,
                "original_claim": claimed_price,
                "verified_price": base_price,
                "material_type": material,
                "depreciation_rate": f"{depreciation_rate * 100:.0f}%",
                "depreciation_amount": round(depreciation_amount, 2),
                "payable_after_dep": round(payable_amount, 2)
            })
        
        # Final calculation
        total_claimed_all = sum(item["original_claim"] for item in payout_details)
        total_payable_before_deductible = sum(item["payable_after_dep"] for item in payout_details)
        final_payable = max(0, total_payable_before_deductible - self.deductible)
        
        result = {
            "bike_model": bike_model,
            "payout_breakdown": payout_details,
            "summary": {
                "total_claimed_amount": round(total_claimed_all, 2),
                "total_verified_value": round(total_verified_amount, 2),
                "total_depreciation": round(total_depreciation, 2),
                "subtotal_after_depreciation": round(total_payable_before_deductible, 2),
                "compulsory_deductible": self.deductible,
                "final_payable_amount": round(final_payable, 2)
            }
        }
        
        logger.info(f"Payout calculated: Final Payable = INR {final_payable}")
        return result

if __name__ == "__main__":
    print("Policy Agent Initialized.")
