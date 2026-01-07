"""
FedEx DCA Platform - Collections Playbook Engine

Responsible for:
- Defining collection strategy playbooks
- Auto-assigning playbooks based on case attributes
- Providing step-by-step guidance for DCAs
"""

from typing import Dict, Any, List, Optional


# Define playbook templates
PLAYBOOKS = {
    "PLAYBOOK_A": {
        "name": "Low-Risk SMB",
        "description": "Soft approach for first-time or low-risk small businesses",
        "steps": [
            {"action": "Send email reminder", "timing": "Immediately", "channel": "EMAIL"},
            {"action": "Wait for response", "timing": "48 hours", "channel": None},
            {"action": "Follow-up phone call", "timing": "Day 3", "channel": "PHONE"},
            {"action": "Offer 30-day extension if needed", "timing": "During call", "channel": "PHONE"},
            {"action": "Set payment plan if requested", "timing": "As needed", "channel": "EMAIL/PHONE"},
        ],
    },
    "PLAYBOOK_B": {
        "name": "High-Risk Enterprise",
        "description": "Immediate action for high-value, high-risk corporate accounts",
        "steps": [
            {"action": "Call immediately", "timing": "Within 4 hours", "channel": "PHONE"},
            {"action": "Escalate to senior DCA if no response", "timing": "24 hours", "channel": "ESCALATION"},
            {"action": "Involve account manager", "timing": "48 hours", "channel": "ESCALATION"},
            {"action": "Send formal demand letter", "timing": "Day 7", "channel": "EMAIL"},
            {"action": "Prepare legal escalation", "timing": "Day 14", "channel": "LEGAL"},
        ],
    },
    "PLAYBOOK_C": {
        "name": "Chronic Late-Payer",
        "description": "Direct approach for customers with history of broken promises",
        "steps": [
            {"action": "Skip email, call directly", "timing": "Immediately", "channel": "PHONE"},
            {"action": "Offer split payment plan only", "timing": "During call", "channel": "PHONE"},
            {"action": "Set weekly check-in schedule", "timing": "Ongoing", "channel": "PHONE"},
            {"action": "Escalate on first missed payment", "timing": "Immediately on breach", "channel": "ESCALATION"},
            {"action": "No extensions without manager approval", "timing": "Always", "channel": "POLICY"},
        ],
    },
    "PLAYBOOK_D": {
        "name": "First-Time Overdue",
        "description": "Friendly approach for customers with clean payment history",
        "steps": [
            {"action": "Send soft reminder email", "timing": "Immediately", "channel": "EMAIL"},
            {"action": "Wait for response", "timing": "72 hours", "channel": None},
            {"action": "Friendly courtesy call", "timing": "Day 4", "channel": "PHONE"},
            {"action": "Assume payment coming, set follow-up", "timing": "Day 7", "channel": "INTERNAL"},
            {"action": "Only escalate if no response by day 14", "timing": "Day 14", "channel": "ESCALATION"},
        ],
    },
    "PLAYBOOK_E": {
        "name": "90+ Days Overdue",
        "description": "Immediate escalation for severely aged accounts",
        "steps": [
            {"action": "Immediate escalation to legal review", "timing": "Within 24 hours", "channel": "LEGAL"},
            {"action": "Send final demand letter", "timing": "Day 1", "channel": "EMAIL/CERTIFIED_MAIL"},
            {"action": "Prepare write-off documentation", "timing": "Day 3", "channel": "INTERNAL"},
            {"action": "Initiate collections lawsuit if applicable", "timing": "Day 30", "channel": "LEGAL"},
            {"action": "Close case as defaulted", "timing": "Day 60", "channel": "CLOSURE"},
        ],
    },
}


def assign_playbook(case: Dict[str, Any]) -> str:
    """
    Assign a playbook ID based on case attributes.

    Logic:
    - If days_overdue >= 90 → PLAYBOOK_E
    - If broken_ptp_count > 2 → PLAYBOOK_C
    - If segment == 'SMB' AND risk_level == 'Low' → PLAYBOOK_A
    - If risk_level == 'Critical' AND segment in ['LARGE', 'MEDIUM'] → PLAYBOOK_B
    - If days_overdue < 30 AND past_delinquencies == 0 → PLAYBOOK_D
    - Default → PLAYBOOK_A
    """
    days_overdue = case.get("days_overdue", 0)
    segment = case.get("segment", "")
    risk_level = case.get("risk_level", "")
    broken_ptp_count = case.get("broken_ptp_count", 0)
    past_delinquencies = case.get("past_delinquencies", 0)

    # Rule 1: 90+ days
    if days_overdue >= 90:
        return "PLAYBOOK_E"

    # Rule 2: Chronic breaker
    if broken_ptp_count > 2:
        return "PLAYBOOK_C"

    # Rule 3: High-risk enterprise
    if risk_level in ["Critical", "High"] and segment in ["LARGE", "MEDIUM"]:
        return "PLAYBOOK_B"

    # Rule 4: First-time overdue
    if days_overdue < 30 and past_delinquencies == 0:
        return "PLAYBOOK_D"

    # Rule 5: Low-risk SMB
    if segment in ["MICRO", "SMALL"] and risk_level in ["Low", "Medium"]:
        return "PLAYBOOK_A"

    # Default
    return "PLAYBOOK_A"


def get_playbook(playbook_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve playbook details by ID."""
    return PLAYBOOKS.get(playbook_id)


def get_playbook_explanation(case: Dict[str, Any], playbook_id: str) -> str:
    """Generate plain-English explanation of why this playbook was chosen."""
    days_overdue = case.get("days_overdue", 0)
    segment = case.get("segment", "")
    risk_level = case.get("risk_level", "")
    broken_ptp_count = case.get("broken_ptp_count", 0)
    past_delinquencies = case.get("past_delinquencies", 0)

    reasons = []

    if playbook_id == "PLAYBOOK_E":
        reasons.append(f"account is {days_overdue} days overdue (severely aged)")

    if playbook_id == "PLAYBOOK_C":
        reasons.append(f"customer has broken {broken_ptp_count} promises to pay")

    if playbook_id == "PLAYBOOK_B":
        reasons.append(f"high-risk {segment} account requiring immediate escalation")

    if playbook_id == "PLAYBOOK_D":
        reasons.append(f"first-time overdue ({past_delinquencies} prior delinquencies)")

    if playbook_id == "PLAYBOOK_A":
        reasons.append(f"{segment} customer with {risk_level} risk level")

    reason_text = ", ".join(reasons) if reasons else "default strategy"

    return f"This playbook was chosen because: {reason_text}."


def format_playbook_display(playbook: Dict[str, Any]) -> str:
    """Format playbook steps as readable text."""
    lines = [f"**{playbook['name']}**"]
    lines.append(f"_{playbook['description']}_")
    lines.append("")
    lines.append("**Steps:**")

    for i, step in enumerate(playbook["steps"], 1):
        action = step["action"]
        timing = step["timing"]
        channel = step.get("channel", "")

        channel_text = f" [{channel}]" if channel else ""
        lines.append(f"{i}. {action} — _{timing}_{channel_text}")

    return "\n".join(lines)


if __name__ == "__main__":
    # Simple test
    test_case = {
        "case_id": 1,
        "days_overdue": 45,
        "segment": "SMALL",
        "risk_level": "Medium",
        "broken_ptp_count": 0,
        "past_delinquencies": 1,
    }

    playbook_id = assign_playbook(test_case)
    playbook = get_playbook(playbook_id)
    explanation = get_playbook_explanation(test_case, playbook_id)

    print(f"Assigned: {playbook_id}")
    print(explanation)
    print("\n" + format_playbook_display(playbook))
