"""
FedEx DCA Platform - Role-Based Permissions

Defines which roles can access which pages and perform which actions.
"""

# Page access by role
ROLE_PERMISSIONS = {
    "Executive": [
        "Portfolio Dashboard",
        "Cash Flow Forecast",
        "DCA Scoreboard",
        "About",
    ],
    "Manager": [
        "Portfolio Dashboard",
        "Priority List",
        "Case Management",
        "DCA Scoreboard",
        "DCA Queue (My Queue)",
        "Allocation Detail View",
        "Audit Trail",
        "Cash Flow Forecast",
        "DCA Profiles",
        "About",
    ],
    "DCA Agent": [
        "DCA Queue (My Queue)",
        "Case Management",
        "About",
    ],
    "Analyst": [
        "Portfolio Dashboard",
        "Priority List",
        "DCA Scoreboard",
        "Allocation Detail View",
        "Cash Flow Forecast",
        "About",
    ],
    "Auditor": [
        "Audit Trail",
        "Case Management",
        "About",
    ],
}

# Action permissions by role
ACTION_PERMISSIONS = {
    "Executive": {
        "view_cases": True,
        "edit_cases": False,
        "allocate_cases": False,
        "reassign_cases": False,
        "view_audit_log": False,
        "export_data": True,
        "manage_dcas": False,
    },
    "Manager": {
        "view_cases": True,
        "edit_cases": True,
        "allocate_cases": True,
        "reassign_cases": True,
        "view_audit_log": True,
        "export_data": True,
        "manage_dcas": True,
    },
    "DCA Agent": {
        "view_cases": True,  # Only their own
        "edit_cases": True,  # Only their own
        "allocate_cases": False,
        "reassign_cases": False,
        "view_audit_log": False,
        "export_data": False,
        "manage_dcas": False,
    },
    "Analyst": {
        "view_cases": True,
        "edit_cases": False,
        "allocate_cases": False,
        "reassign_cases": False,
        "view_audit_log": False,
        "export_data": True,
        "manage_dcas": False,
    },
    "Auditor": {
        "view_cases": True,  # Read-only
        "edit_cases": False,
        "allocate_cases": False,
        "reassign_cases": False,
        "view_audit_log": True,
        "export_data": True,
        "manage_dcas": False,
    },
}


def can_perform_action(role: str, action: str) -> bool:
    """Check if a role can perform a specific action."""
    return ACTION_PERMISSIONS.get(role, {}).get(action, False)


def get_default_page(role: str) -> str:
    """Get the default landing page for a role."""
    defaults = {
        "Executive": "Portfolio Dashboard",
        "Manager": "Portfolio Dashboard",
        "DCA Agent": "DCA Queue (My Queue)",
        "Analyst": "Portfolio Dashboard",
        "Auditor": "Audit Trail",
    }
    return defaults.get(role, "About")
