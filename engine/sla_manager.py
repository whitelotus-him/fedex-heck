"""
FedEx DCA Platform - SLA Manager

Responsible for:
- Calculating SLA due dates
- Checking breach status
- Auto-flagging at-risk or breached cases
"""

from datetime import datetime, timedelta
from typing import Dict, Any, Optional

from config import SLA_FIRST_CONTACT, SLA_WEEKLY_UPDATE, get_resolution_sla_hours


def parse_datetime(dt_str: Optional[str]) -> Optional[datetime]:
    """Parse ISO datetime string, return None if invalid."""
    if not dt_str:
        return None
    try:
        return datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    except:
        return None


def calculate_first_contact_due(case: Dict[str, Any]) -> datetime:
    """Return the due datetime for first contact (24 hours from creation)."""
    created_at = parse_datetime(case.get("created_at"))
    if not created_at:
        created_at = datetime.now()
    return created_at + timedelta(hours=SLA_FIRST_CONTACT)


def calculate_resolution_due(case: Dict[str, Any]) -> datetime:
    """Return the due datetime for resolution (varies by amount)."""
    created_at = parse_datetime(case.get("created_at"))
    if not created_at:
        created_at = datetime.now()

    amount = case.get("amount_due", 0) or 0
    hours = get_resolution_sla_hours(amount)
    return created_at + timedelta(hours=hours)


def check_sla_status(due_at: datetime) -> str:
    """
    Return SLA status:
    - 'ON_TIME' if due_at is in the future
    - 'AT_RISK' if due within 25% of remaining time
    - 'BREACHED' if past due
    """
    now = datetime.now()
    if now >= due_at:
        return "BREACHED"

    time_left = (due_at - now).total_seconds()
    time_since_start = 24 * 3600  # assume 24h window for simplicity
    if time_left < time_since_start * 0.25:
        return "AT_RISK"

    return "ON_TIME"


def get_case_sla_summary(case: Dict[str, Any]) -> Dict[str, Any]:
    """
    Return a summary of SLA statuses for a case:
    {
        "first_contact_due": datetime,
        "first_contact_status": "ON_TIME" | "AT_RISK" | "BREACHED",
        "resolution_due": datetime,
        "resolution_status": "ON_TIME" | "AT_RISK" | "BREACHED"
    }
    """
    fc_due = calculate_first_contact_due(case)
    res_due = calculate_resolution_due(case)

    return {
        "first_contact_due": fc_due,
        "first_contact_status": check_sla_status(fc_due),
        "resolution_due": res_due,
        "resolution_status": check_sla_status(res_due),
    }


if __name__ == "__main__":
    # Simple test
    mock_case = {
        "case_id": 1,
        "amount_due": 50000,
        "created_at": (datetime.now() - timedelta(hours=20)).isoformat(),
    }
    summary = get_case_sla_summary(mock_case)
    print(summary)
