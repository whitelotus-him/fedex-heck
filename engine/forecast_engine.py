"""
FedEx DCA Platform - Cash Flow Forecast Engine

Responsible for:
- Predicting cash recovery over 30/60/90 day periods
- Calculating confidence intervals
- Providing scenario analysis
"""

from typing import Dict, Any, List
from datetime import datetime, timedelta


def calculate_recovery_probability(case: Dict[str, Any]) -> float:
    """
    Estimate probability of recovery for a case.
    
    Based on:
    - Days overdue
    - Risk level
    - Customer behavior
    - DCA assignment quality
    """
    days_overdue = case.get("days_overdue", 0)
    risk_level = case.get("risk_level", "Medium")
    status = case.get("status", "NEW")
    broken_ptp = case.get("broken_ptp_count", 0)
    
    # Base probability by risk level
    risk_prob = {
        "Low": 0.85,
        "Medium": 0.65,
        "High": 0.45,
        "Critical": 0.25,
    }
    base_prob = risk_prob.get(risk_level, 0.50)
    
    # Adjust by days overdue (decay factor)
    if days_overdue <= 30:
        age_factor = 1.0
    elif days_overdue <= 60:
        age_factor = 0.8
    elif days_overdue <= 90:
        age_factor = 0.6
    else:
        age_factor = 0.3
    
    # Adjust by status
    status_factor = {
        "NEW": 0.9,
        "ASSIGNED": 0.95,
        "IN_PROGRESS": 1.0,
        "PROMISE_TO_PAY": 0.7,  # Lower because PTPs often break
        "ESCALATED": 0.5,
        "LEGAL": 0.2,
    }.get(status, 0.8)
    
    # Adjust by broken PTP history
    ptp_penalty = max(0, 1 - (broken_ptp * 0.15))
    
    # Combine factors
    probability = base_prob * age_factor * status_factor * ptp_penalty
    
    return max(0.05, min(0.95, probability))  # Clamp between 5% and 95%


def estimate_days_to_recovery(case: Dict[str, Any]) -> int:
    """
    Estimate how many days until this case is likely to be recovered.
    
    Based on:
    - DCA avg_days_to_recovery
    - Case complexity
    - Days already overdue
    """
    days_overdue = case.get("days_overdue", 0)
    amount_due = case.get("amount_due", 0)
    risk_level = case.get("risk_level", "Medium")
    
    # Base recovery time by risk
    base_days = {
        "Low": 15,
        "Medium": 30,
        "High": 45,
        "Critical": 60,
    }.get(risk_level, 30)
    
    # Larger amounts take longer
    if amount_due > 100000:
        base_days += 15
    elif amount_due > 50000:
        base_days += 7
    
    # Already overdue cases take longer
    if days_overdue > 60:
        base_days += 20
    elif days_overdue > 30:
        base_days += 10
    
    return base_days


def forecast_recovery(cases: List[Dict[str, Any]], horizon_days: int = 90) -> Dict[str, Any]:
    """
    Generate cash flow forecast for the portfolio.
    
    Returns:
    - Expected recovery by period (30/60/90 days)
    - Breakdown by risk level
    - Confidence intervals
    - Scenario analysis
    """
    now = datetime.now()
    
    # Initialize buckets
    forecast = {
        "total_outstanding": 0,
        "0_30_days": {"expected": 0, "cases": []},
        "31_60_days": {"expected": 0, "cases": []},
        "61_90_days": {"expected": 0, "cases": []},
        "90_plus_days": {"expected": 0, "cases": []},
        "by_risk": {
            "Low": 0,
            "Medium": 0,
            "High": 0,
            "Critical": 0,
        },
        "by_status": {},
    }
    
    for case in cases:
        status = case.get("status", "NEW")
        
        # Skip resolved/closed cases
        if status in ["RESOLVED", "CLOSED", "WRITTEN_OFF"]:
            continue
        
        amount_due = case.get("amount_due", 0)
        forecast["total_outstanding"] += amount_due
        
        # Calculate recovery probability and timing
        prob = calculate_recovery_probability(case)
        days_to_recovery = estimate_days_to_recovery(case)
        expected_recovery = amount_due * prob
        
        risk_level = case.get("risk_level", "Medium")
        forecast["by_risk"][risk_level] += expected_recovery
        
        # Bucket by expected recovery time
        if days_to_recovery <= 30:
            forecast["0_30_days"]["expected"] += expected_recovery
            forecast["0_30_days"]["cases"].append(case["case_id"])
        elif days_to_recovery <= 60:
            forecast["31_60_days"]["expected"] += expected_recovery
            forecast["31_60_days"]["cases"].append(case["case_id"])
        elif days_to_recovery <= 90:
            forecast["61_90_days"]["expected"] += expected_recovery
            forecast["61_90_days"]["cases"].append(case["case_id"])
        else:
            forecast["90_plus_days"]["expected"] += expected_recovery
            forecast["90_plus_days"]["cases"].append(case["case_id"])
        
        # Track by status
        if status not in forecast["by_status"]:
            forecast["by_status"][status] = 0
        forecast["by_status"][status] += expected_recovery
    
    # Calculate cumulative
    forecast["cumulative_30"] = forecast["0_30_days"]["expected"]
    forecast["cumulative_60"] = (
        forecast["0_30_days"]["expected"] + forecast["31_60_days"]["expected"]
    )
    forecast["cumulative_90"] = (
        forecast["0_30_days"]["expected"]
        + forecast["31_60_days"]["expected"]
        + forecast["61_90_days"]["expected"]
    )
    
    # Calculate recovery rate
    if forecast["total_outstanding"] > 0:
        forecast["recovery_rate_90_days"] = (
            forecast["cumulative_90"] / forecast["total_outstanding"]
        )
    else:
        forecast["recovery_rate_90_days"] = 0
    
    # Scenario analysis (simple multipliers)
    forecast["scenarios"] = {
        "pessimistic": forecast["cumulative_90"] * 0.7,
        "realistic": forecast["cumulative_90"],
        "optimistic": forecast["cumulative_90"] * 1.2,
    }
    
    return forecast


if __name__ == "__main__":
    # Simple test
    test_cases = [
        {
            "case_id": 1,
            "amount_due": 50000,
            "days_overdue": 20,
            "risk_level": "Low",
            "status": "IN_PROGRESS",
            "broken_ptp_count": 0,
        },
        {
            "case_id": 2,
            "amount_due": 100000,
            "days_overdue": 70,
            "risk_level": "High",
            "status": "ESCALATED",
            "broken_ptp_count": 2,
        },
    ]
    
    forecast = forecast_recovery(test_cases, horizon_days=90)
    print("Total Outstanding:", forecast["total_outstanding"])
    print("Expected Recovery (90 days):", forecast["cumulative_90"])
    print("Recovery Rate:", forecast["recovery_rate_90_days"])
