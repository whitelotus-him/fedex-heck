"""
FedEx DCA Platform - Mock Data Generator

Adds:
- Customer behavior features
- Risk_score as a function of days_overdue + behavior
"""

import random
from datetime import datetime, timedelta
from typing import List, Dict, Any

from config import (
    DEMO_NUM_CASES,
    DEMO_NUM_DCAS,
    DEMO_NUM_HISTORICAL,
    INDUSTRIES,
    GEOGRAPHIES,
    get_risk_level,
    get_segment,
)
from database.schema import initialize_database
from database import db_manager


# -------------------------------------------------------------------------
# HELPER FUNCTIONS
# -------------------------------------------------------------------------
def random_customer_name(index: int) -> str:
    prefixes = ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Omega", "Sigma", "Nova"]
    suffixes = ["Corp", "Ltd", "Inc", "Logistics", "Systems", "Enterprises", "Global"]
    return f"{random.choice(prefixes)} {random.choice(suffixes)} {index}"


def random_due_date() -> datetime:
    """Generate a due date somewhere in the past 30-180 days."""
    days_ago = random.randint(30, 180)
    return datetime.today() - timedelta(days=days_ago)


def random_amount() -> float:
    """Generate a realistic overdue amount."""
    bands = [
        (500, 5000),
        (5000, 25000),
        (25000, 100000),
        (100000, 250000),
    ]
    band = random.choice(bands)
    return round(random.uniform(*band), 2)


def random_dca_name(index: int) -> str:
    prefixes = ["DCA", "Collect", "Recover", "Prime", "Secure", "Focus"]
    suffixes = ["Partners", "Solutions", "Services", "Group", "Agency"]
    return f"{random.choice(prefixes)}-{index} {random.choice(suffixes)}"


# -------------------------------------------------------------------------
# BEHAVIOR FEATURE GENERATION
# -------------------------------------------------------------------------
def generate_behavior_features() -> Dict[str, Any]:
    """
    Mock customer behavior profile:

    - avg_days_to_pay: 5–90
    - past_delinquencies: 0–5
    - broken_ptp_count: 0–3
    - contact_response_rate: 0–1
    """
    avg_days_to_pay = random.randint(5, 90)
    past_delinquencies = random.randint(0, 5)
    broken_ptp_count = random.randint(0, 3)
    contact_response_rate = round(random.uniform(0.1, 0.95), 2)

    return {
        "avg_days_to_pay": avg_days_to_pay,
        "past_delinquencies": past_delinquencies,
        "broken_ptp_count": broken_ptp_count,
        "contact_response_rate": contact_response_rate,
    }


def compute_risk_score(days_overdue: int, behavior: Dict[str, Any]) -> float:
    """
    Continuous risk score 0–100 based on:

    - days_overdue (40%)
    - avg_days_to_pay (15%)
    - past_delinquencies (20%)
    - broken_ptp_count (15%)
    - contact_response_rate (10%, lower response => higher risk)
    """

    # Normalize components into 0–1
    days_component = min(days_overdue / 180.0, 1.0)  # 0–180+ days
    avg_pay_component = min(behavior["avg_days_to_pay"] / 90.0, 1.0)
    delinquency_component = min(behavior["past_delinquencies"] / 5.0, 1.0)
    broken_ptp_component = min(behavior["broken_ptp_count"] / 3.0, 1.0)
    response_component = 1.0 - behavior["contact_response_rate"]  # low response => high risk

    score_0_1 = (
        0.40 * days_component
        + 0.15 * avg_pay_component
        + 0.20 * delinquency_component
        + 0.15 * broken_ptp_component
        + 0.10 * response_component
    )

    return round(score_0_1 * 100, 1)


def map_score_to_risk_level(score: float) -> str:
    """Map continuous score to band label for display."""
    if score >= 75:
        return "Critical"
    if score >= 50:
        return "High"
    if score >= 25:
        return "Medium"
    return "Low"


# -------------------------------------------------------------------------
# DCA PROFILE GENERATION
# -------------------------------------------------------------------------
def generate_mock_dcas(num_dcas: int) -> List[Dict[str, Any]]:
    dcas: List[Dict[str, Any]] = []

    for i in range(1, num_dcas + 1):
        industry_focus = random.choice(INDUSTRIES)
        geography_focus = random.choice(GEOGRAPHIES)
        segment_focus = random.choice(["MICRO", "SMALL", "MEDIUM", "LARGE"])

        max_capacity = random.randint(30, 80)
        base_success_rate = round(random.uniform(0.5, 0.85), 2)
        avg_days_to_recovery = random.randint(30, 90)

        dcas.append(
            {
                "name": random_dca_name(i),
                "specialization_industry": industry_focus,
                "specialization_geography": geography_focus,
                "specialization_segment": segment_focus,
                "max_capacity": max_capacity,
                "current_load": 0,
                "base_success_rate": base_success_rate,
                "avg_days_to_recovery": float(avg_days_to_recovery),
            }
        )

    return dcas


# -------------------------------------------------------------------------
# CASE GENERATION
# -------------------------------------------------------------------------
def generate_mock_cases(num_cases: int, dca_ids: List[int]) -> List[Dict[str, Any]]:
    cases: List[Dict[str, Any]] = []

    for i in range(1, num_cases + 1):
        customer_id = f"CUST-{1000 + i}"
        customer_name = random_customer_name(i)
        amount = random_amount()
        due_date_dt = random_due_date()
        due_date_str = due_date_dt.strftime("%Y-%m-%d")
        days_overdue = (datetime.today() - due_date_dt).days

        industry = random.choice(INDUSTRIES)
        geography = random.choice(GEOGRAPHIES)
        segment = get_segment(amount)

        behavior = generate_behavior_features()
        risk_score = compute_risk_score(days_overdue, behavior)
        risk_level = map_score_to_risk_level(risk_score)

        cases.append(
            {
                "customer_id": customer_id,
                "customer_name": customer_name,
                "amount_due": amount,
                "due_date": due_date_str,
                "days_overdue": days_overdue,
                "industry": industry,
                "geography": geography,
                "segment": segment,
                "avg_days_to_pay": behavior["avg_days_to_pay"],
                "past_delinquencies": behavior["past_delinquencies"],
                "broken_ptp_count": behavior["broken_ptp_count"],
                "contact_response_rate": behavior["contact_response_rate"],
                "risk_level": risk_level,
                "risk_score": risk_score,
                "status": "NEW",
                "assigned_dca_id": None,
            }
        )

    return cases


# -------------------------------------------------------------------------
# HISTORICAL CASE GENERATION (unchanged, still simple)
# -------------------------------------------------------------------------
def generate_mock_historical_cases(
    num_records: int, dca_ids: List[int]
) -> List[Dict[str, Any]]:
    historical: List[Dict[str, Any]] = []

    for _ in range(num_records):
        amount = random_amount()
        segment = get_segment(amount)
        industry = random.choice(INDUSTRIES)
        geography = random.choice(GEOGRAPHIES)
        risk_level = random.choice(["Critical", "High", "Medium", "Low"])

        assigned_dca_id = random.choice(dca_ids)

        base_default_prob = {"Critical": 0.5, "High": 0.3, "Medium": 0.15, "Low": 0.05}[
            risk_level
        ]
        outcome_default = random.random() < base_default_prob
        outcome = "DEFAULT" if outcome_default else "PAID"

        if outcome == "PAID":
            recovery_rate = round(random.uniform(0.6, 1.0), 2)
        else:
            recovery_rate = round(random.uniform(0.0, 0.4), 2)

        days_to_resolution = random.randint(15, 120)

        historical.append(
            {
                "customer_segment": segment,
                "industry": industry,
                "geography": geography,
                "amount": amount,
                "risk_level": risk_level,
                "assigned_dca_id": assigned_dca_id,
                "outcome": outcome,
                "recovery_rate": recovery_rate,
                "days_to_resolution": days_to_resolution,
            }
        )

    return historical


# -------------------------------------------------------------------------
# SEEDING FUNCTIONS
# -------------------------------------------------------------------------
def seed_dcas() -> List[int]:
    dca_ids: List[int] = []
    dcas = generate_mock_dcas(DEMO_NUM_DCAS)

    for dca in dcas:
        dca_id = db_manager.insert_dca(dca)
        dca_ids.append(dca_id)

    return dca_ids


def seed_cases(dca_ids: List[int]) -> List[int]:
    case_ids: List[int] = []
    cases = generate_mock_cases(DEMO_NUM_Cases := DEMO_NUM_CASES, dca_ids=dca_ids)

    for case in cases:
        case_id = db_manager.insert_case(case)
        case_ids.append(case_id)

    return case_ids


def seed_historical_cases(dca_ids: List[int]) -> List[int]:
    hist_ids: List[int] = []
    historical = generate_mock_historical_cases(DEMO_NUM_HISTORICAL, dca_ids)

    for hist in historical:
        hist_id = db_manager.insert_historical_case(hist)
        hist_ids.append(hist_id)

    return hist_ids


def seed_all() -> None:
    print("Initializing database schema...")
    initialize_database()

    print("Seeding DCA profiles...")
    dca_ids = seed_dcas()
    print(f"Inserted {len(dca_ids)} DCAs.")

    print("Seeding current portfolio cases...")
    case_ids = seed_cases(dca_ids)
    print(f"Inserted {len(case_ids)} cases.")

    print("Seeding historical allocation outcomes...")
    hist_ids = seed_historical_cases(dca_ids)
    print(f"Inserted {len(hist_ids)} historical cases.")

    print("\nMock data generation complete! ✓")


if __name__ == "__main__":
    seed_all()
