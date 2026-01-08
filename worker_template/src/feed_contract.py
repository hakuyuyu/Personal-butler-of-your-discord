from typing import Dict, List, Optional
from .models import NormalizedFlow

class FeedContractEngine:
    def __init__(self):
        pass

    def apply(self, 
              sentiment: str, 
              option_type: str, 
              flags: List[str], 
              contract: Dict) -> str:
        """
        Apply contract rules to determine the classified position.
        
        Args:
            sentiment: "bullish" or "bearish"
            option_type: "call" or "put"
            flags: List of action flags detected (e.g. ["STO", "BTO"])
            contract: The FeedContract configuration dictionary
            
        Returns:
            One of: long_call, long_put, short_call, short_put, close_call, close_put, unknown
        """
        rules = contract.get("encoding_rules", {})
        priority_flags = contract.get("action_flag_priority", ["STO", "BTO", "STC", "BTC"])
        defaults = contract.get("defaults", {"no_flag_action": "buy_side"})

        # 1. Check Action Flags (Strict Precedence)
        for flag in priority_flags:
            if flag in flags:
                # Map flag to position
                if flag == "BTO":
                    return f"long_{option_type}"
                elif flag == "STO":
                    return f"short_{option_type}"
                elif flag == "BTC": # Buy to Close
                    return f"close_{option_type}"
                elif flag == "STC": # Sell to Close
                    return f"close_{option_type}" # Direction ambiguous without more info, but it is a close
        
        # 2. Apply Encoding Rules
        key = f"{sentiment}_{option_type}".lower()
        if key in rules:
            return rules[key]
            
        # 3. Default Fallback
        default_action = defaults.get("no_flag_action", "buy_side")
        if default_action == "buy_side":
             return f"long_{option_type}"
        elif default_action == "sell_side":
             return f"short_{option_type}"
             
        return "unknown"
