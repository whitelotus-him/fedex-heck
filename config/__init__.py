"""
Configuration package for FedEx DCA Platform.
"""

# Streamlit settings
PAGE_TITLE = "FedEx DCA Platform"
PAGE_ICON = "📦"
LAYOUT = "wide"

# Database configuration
DATABASE_PATH = "fedex_dca.db"

# Allocation engine weights
ALLOCATION_WEIGHTS = {
    "industry_match": 0.30,
    "geography_match": 0.25,
    "segment_match": 0.20,
    "workload_balance": 0.15,
    "success_rate": 0.10,
}

# SLA timeframes (in hours)
SLA_FIRST_CONTACT = 24      # 24 hours for first contact
SLA_WEEKLY_UPDATE = 168     # 7 days (168 hours) for weekly updates
SLA_RESOLUTION = 720        # 30 days (720 hours) for resolution

# Risk scoring thresholds
RISK_THRESHOLDS = {
    "low": 40,
    "medium": 65,
    "high": 85,
}

# Workflow state machine
VALID_STATUS_TRANSITIONS = {
    "NEW": ["ASSIGNED"],
    "ASSIGNED": ["IN_PROGRESS", "NEW"],
    "IN_PROGRESS": ["PROMISE_TO_PAY", "ESCALATED", "RESOLVED"],
    "PROMISE_TO_PAY": ["IN_PROGRESS", "RESOLVED", "ESCALATED"],
    "ESCALATED": ["LEGAL", "RESOLVED", "IN_PROGRESS"],
    "LEGAL": ["RESOLVED", "WRITTEN_OFF"],
    "RESOLVED": ["CLOSED"],
    "CLOSED": [],
    "WRITTEN_OFF": [],
}


# SLA calculation functions
def get_resolution_sla_hours(risk_level: str) -> int:
    """
    Get resolution SLA in hours based on risk level.
    
    Args:
        risk_level: Risk level (Low, Medium, High, Critical)
    
    Returns:
        SLA hours
    """
    sla_map = {
        "Low": 720,      # 30 days
        "Medium": 480,   # 20 days
        "High": 360,     # 15 days
        "Critical": 240, # 10 days
    }
    return sla_map.get(risk_level, 720)
