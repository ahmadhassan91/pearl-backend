"""
Intervention Recommendation Service.
Provides actionable recommendations based on equity factors and risk profiles.
"""

from typing import List, Dict, Optional

class InterventionService:
    @staticmethod
    def get_recommendations(participant_data: Dict) -> List[Dict[str, str]]:
        """
        Generate recommendations based on:
        - Access Tier (Phone/No Phone)
        - Risk Level
        - Barrier Index
        - Language Match
        """
        recs = []
        
        # Access Tier Logic
        if participant_data.get('access_tier') == 'no_phone':
            if participant_data.get('disengagement_risk', 0) > 50:
                recs.append({
                    "action": "Dispatch Field Worker",
                    "owner": "Field Team",
                    "reason": "High risk with no phone connectivity. Direct contact required.",
                    "priority": "Critical"
                })
            else:
                recs.append({
                    "action": "Community Health Worker Visit",
                    "owner": "Community Partner",
                    "reason": "Routine check-in for unconnected participant.",
                    "priority": "Medium"
                })
        
        elif participant_data.get('access_tier') == 'shared_phone':
             recs.append({
                "action": "SMS Reminder + Call Window",
                "owner": "Call Center",
                "reason": "Shared phone - specific timing needed.",
                "priority": "High"
            })
            
        # Language Logic
        if not participant_data.get('language_match'):
             recs.append({
                "action": "Assign Translator",
                "owner": "Site Coordinator",
                "reason": "Language mismatch detected. Ensure localized materials.",
                "priority": "High"
            })
            
        # Barrier Logic (Structural)
        if participant_data.get('barrier_index', 0) > 60:
             recs.append({
                "action": "Transport Voucher Allocation",
                "owner": "Social Services",
                "reason": "High structural barrier index. Mitigation needed.",
                "priority": "Medium"
            })
            
        # Default Logic
        if not recs and participant_data.get('disengagement_risk', 0) > 70:
             recs.append({
                "action": "Intensive Case Management",
                "owner": "Clinical Team",
                "reason": "High predicted disengagement risk.",
                "priority": "Critical"
            })
            
        return recs

intervention_service = InterventionService()
