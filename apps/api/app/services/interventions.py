"""
Intervention recommendation service.

The UI only renders a small recommendation card, so the service focuses on
turning risk factors into clear "why + what next" operational guidance.
"""

from typing import Dict, List


class InterventionService:
    """Build concise, demo-safe operational recommendations."""

    @staticmethod
    def _context(participant_data: Dict) -> Dict[str, object]:
        province = participant_data.get("province_name") or "South Africa pilot"
        risk_score = int(round(participant_data.get("risk_score") or participant_data.get("disengagement_risk") or 0))
        missed_visits = int(participant_data.get("missed_visits_30d") or 0)
        days_since_contact = participant_data.get("days_since_last_contact")
        days_since_contact = int(days_since_contact) if days_since_contact is not None else None
        language = participant_data.get("preferred_language") or "preferred language"
        distance_km = float(participant_data.get("distance_km") or 0)
        return {
            "province": province,
            "risk_score": risk_score,
            "missed_visits": missed_visits,
            "days_since_contact": days_since_contact,
            "language": language,
            "distance_km": distance_km,
        }

    @staticmethod
    def _days_text(days_since_contact: int | None) -> str:
        if days_since_contact is None:
            return "recent contact timing is unclear"
        if days_since_contact == 0:
            return "the last contact was today"
        if days_since_contact == 1:
            return "the last contact was 1 day ago"
        return f"the last contact was {days_since_contact} days ago"

    @staticmethod
    def _append(recommendations: List[Dict[str, str]], action: str, owner: str, reason: str, priority: str) -> None:
        existing_actions = {item["action"] for item in recommendations}
        if action in existing_actions:
            return
        recommendations.append(
            {
                "action": action,
                "owner": owner,
                "reason": reason,
                "priority": priority,
            }
        )

    def get_recommendations(self, participant_data: Dict) -> List[Dict[str, str]]:
        """
        Generate operationally oriented recommendations for the demo workflow.

        Expected inputs include the participant's connectivity, risk score,
        missed visits, contact gap, language fit, and province label.
        """
        recs: List[Dict[str, str]] = []
        ctx = self._context(participant_data)

        province = str(ctx["province"])
        risk_score = int(ctx["risk_score"])
        missed_visits = int(ctx["missed_visits"])
        days_since_contact = ctx["days_since_contact"]
        language = str(ctx["language"])
        distance_km = float(ctx["distance_km"])

        urgent = risk_score >= 70 or missed_visits >= 2 or (days_since_contact is not None and days_since_contact >= 10)
        elevated = risk_score >= 50 or missed_visits >= 1 or (days_since_contact is not None and days_since_contact >= 7)

        access_tier = participant_data.get("access_tier")
        if access_tier == "no_phone":
            self._append(
                recs,
                action="Field Worker Visit within 24h",
                owner=f"{province} Field Outreach Team",
                reason=(
                    f"Why: no direct phone access and {_days_text(days_since_contact)}. "
                    "What next: assign a community tracer, confirm the physical route, "
                    "and log an in-person follow-up before the next visit window closes."
                ),
                priority="Critical" if urgent else "High",
            )
        elif access_tier == "shared_phone":
            self._append(
                recs,
                action="SMS Reminder + Evening Call Window",
                owner=f"{province} Retention Coordinator",
                reason=(
                    f"Why: participant relies on a shared handset and {_days_text(days_since_contact)}. "
                    "What next: send a short SMS first, then attempt a call in the agreed evening window "
                    "before escalating to a field visit."
                ),
                priority="High" if elevated else "Medium",
            )
        elif elevated:
            self._append(
                recs,
                action="Same-Day Retention Call",
                owner=f"{province} Site Coordinator",
                reason=(
                    f"Why: risk score is {risk_score}/100 with {missed_visits} missed visit(s). "
                    "What next: complete a live call today, confirm the next appointment, and document barriers."
                ),
                priority="High" if urgent else "Medium",
            )

        if not participant_data.get("language_match"):
            self._append(
                recs,
                action="Assign Preferred-Language Script",
                owner=f"{province} Site Coordinator",
                reason=(
                    f"Why: current outreach appears mismatched to the participant's preferred language ({language}). "
                    "What next: switch to translated materials or an interpreter before the next outreach attempt."
                ),
                priority="High",
            )

        if participant_data.get("barrier_index", 0) and float(participant_data.get("barrier_index") or 0) >= 60:
            self._append(
                recs,
                action="Transport Support + Visit Planning",
                owner=f"{province} Participant Support Desk",
                reason=(
                    "Why: structural barriers are materially increasing disengagement risk. "
                    "What next: pre-authorize a transport voucher, confirm travel timing, "
                    "and bundle any same-day services to reduce repeat trips."
                ),
                priority="High" if elevated else "Medium",
            )
        elif distance_km >= 25:
            self._append(
                recs,
                action="Travel Burden Check-In",
                owner=f"{province} Participant Support Desk",
                reason=(
                    f"Why: the participant travels roughly {distance_km:.0f} km to site. "
                    "What next: verify transport feasibility and consider combining outreach with the next clinic visit."
                ),
                priority="Medium",
            )

        if urgent:
            self._append(
                recs,
                action="Escalate in Provincial Retention Huddle",
                owner=f"{province} Study Operations Lead",
                reason=(
                    f"Why: the case meets same-week escalation criteria with score {risk_score}/100 "
                    f"and {missed_visits} missed visit(s). What next: review in the next retention huddle, "
                    "assign an owner, and track closure on the mitigation plan."
                ),
                priority="Critical",
            )

        if not recs:
            self._append(
                recs,
                action="Routine Check-In Call",
                owner=f"{province} Site Coordinator",
                reason=(
                    f"Why: current risk is manageable at {risk_score}/100. "
                    "What next: keep the participant on the standard reminder schedule and re-score after the next visit."
                ),
                priority="Medium",
            )

        priority_order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
        recs.sort(key=lambda item: (priority_order.get(item["priority"], 99), item["action"]))
        return recs[:4]


intervention_service = InterventionService()
