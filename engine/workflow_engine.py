"""
FedEx DCA Platform - Workflow Engine

Responsible for:
- Enforcing valid status transitions (state machine)
- Providing helper functions to move a case through the lifecycle
"""

from typing import Dict, Any, List

from config import VALID_STATUS_TRANSITIONS
from database import db_manager


class InvalidTransitionError(Exception):
    """Raised when an invalid status transition is attempted."""


def get_valid_next_statuses(current_status: str) -> List[str]:
    """Return the list of allowed next statuses for a given current status."""
    current_status = (current_status or "NEW").upper()
    return VALID_STATUS_TRANSITIONS.get(current_status, [])


def validate_transition(current_status: str, new_status: str) -> None:
    """Raise InvalidTransitionError if transition is not allowed."""
    current_status_u = (current_status or "NEW").upper()
    new_status_u = new_status.upper()

    allowed = VALID_STATUS_TRANSITIONS.get(current_status_u, [])
    if new_status_u not in allowed:
        raise InvalidTransitionError(
            f"Cannot move from {current_status_u} to {new_status_u}. "
            f"Allowed: {', '.join(allowed) if allowed else 'none'}."
        )


def change_case_status(
    case: Dict[str, Any],
    new_status: str,
    user_role: str = "MANAGER",
    user_name: str = "Demo User",
    notes: str = "",
) -> None:
    """
    Validate and apply a status change, and log the activity.

    - Validates via state machine
    - Updates `cases.status`
    - Inserts a row into `activity_log`
    """
    current_status = case.get("status", "NEW")
    validate_transition(current_status, new_status)

    case_id = case["case_id"]

    # Update case status
    db_manager.update_case_status(case_id=case_id, new_status=new_status.upper())

    # Log activity
    activity = {
        "case_id": case_id,
        "user_role": user_role,
        "user_name": user_name,
        "action_type": "STATUS_CHANGE",
        "old_status": current_status,
        "new_status": new_status.upper(),
        "contact_method": None,
        "contact_outcome": None,
        "notes": notes,
        "ptp_date": None,
        "ptp_amount": None,
    }
    db_manager.log_activity(activity)
