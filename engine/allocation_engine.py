"""
FedEx DCA Platform - Allocation Engine

Responsible for:
- Calculating match scores between cases and DCAs
- Ranking DCAs for each case
- Assigning the best DCA
- Updating DCA workload
"""

from typing import Dict, Any, List, Tuple

import pandas as pd

from config import ALLOCATION_WEIGHTS
from database import db_manager
from models.ml_predictor import add_default_probability


# --------------------------------------------------------------------------
# CORE SCORING LOGIC
# --------------------------------------------------------------------------
def _fit_score(value_case: str, value_dca: str) -> float:
    """Simple categorical match score: 1.0 if match, 0.5 if partial, 0.0 otherwise."""
    if not value_case or not value_dca:
        return 0.0
    if value_case == value_dca:
        return 1.0
    if value_case in value_dca or value_dca in value_case:
        return 0.5
    return 0.0


def _compute_match_components(case: Dict[str, Any], dca: Dict[str, Any]) -> Dict[str, float]:
    """Compute individual match components (industry, region, segment, workload)."""
    industry_fit = _fit_score(case.get("industry", ""), dca.get("specialization_industry", ""))
    region_fit = _fit_score(case.get("geography", ""), dca.get("specialization_geography", ""))
    segment_fit = _fit_score(case.get("segment", ""), dca.get("specialization_segment", ""))

    max_capacity = dca.get("max_capacity") or 1
    current_load = dca.get("current_load") or 0
    workload_ratio = current_load / max_capacity
    workload_penalty = workload_ratio  # higher load => higher penalty

    return {
        "industry_fit": float(industry_fit),
        "region_fit": float(region_fit),
        "segment_fit": float(segment_fit),
        "workload_penalty": float(workload_penalty),
    }


def _compute_match_score(components: Dict[str, float]) -> float:
    """Combine components using ALLOCATION_WEIGHTS."""
    score = (
        components["industry_fit"] * ALLOCATION_WEIGHTS["industry_fit"]
        + components["region_fit"] * ALLOCATION_WEIGHTS["region_fit"]
        + components["segment_fit"] * ALLOCATION_WEIGHTS["segment_fit"]
        - components["workload_penalty"] * ALLOCATION_WEIGHTS["workload_penalty"]
    )
    # Clamp between 0 and 1
    return max(0.0, min(1.0, score))


def rank_dcas_for_case(
    case: Dict[str, Any], dcas: List[Dict[str, Any]]
) -> List[Tuple[Dict[str, Any], Dict[str, float], float]]:
    """
    For a single case, return a list of (dca, components, match_score),
    sorted by match_score descending.
    """
    ranked = []
    for dca in dcas:
        comps = _compute_match_components(case, dca)
        score = _compute_match_score(comps)
        ranked.append((dca, comps, score))

    ranked.sort(key=lambda t: t[2], reverse=True)
    return ranked


# --------------------------------------------------------------------------
# PUBLIC API
# --------------------------------------------------------------------------
def allocate_single_case(case: Dict[str, Any], dcas: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Allocate a single case to the best DCA and persist to DB.

    Returns a dict with:
    - case_id
    - assigned_dca_id
    - match_score
    - components
    """
    ranked = rank_dcas_for_case(case, dcas)
    if not ranked:
        raise ValueError("No DCAs available for allocation")

    best_dca, components, match_score = ranked[0]

    # Update DB: assign case to DCA
    db_manager.assign_case_to_dca(case_id=case["case_id"], dca_id=best_dca["dca_id"])

    # Update DCA load
    new_load = (best_dca.get("current_load") or 0) + 1
    db_manager.update_dca_load(dca_id=best_dca["dca_id"], new_load=new_load)

    allocation_result = {
        "case_id": case["case_id"],
        "assigned_dca_id": best_dca["dca_id"],
        "match_score": match_score,
        "components": components,
        "best_dca": best_dca,
        "ranked": ranked,
    }
    return allocation_result


def allocate_portfolio() -> pd.DataFrame:
    """
    Allocate all currently unassigned cases.

    Steps:
    - Load unassigned cases from DB
    - Add default_probability via ML predictor
    - Load DCA profiles
    - Allocate each case
    - Return a DataFrame of allocation results
    """
    cases = db_manager.get_unassigned_cases()
    if not cases:
        return pd.DataFrame()

    dcas = db_manager.get_all_dcas()
    if not dcas:
        raise ValueError("No DCA profiles found in database")

    cases_df = pd.DataFrame(cases)
    cases_df = add_default_probability(cases_df)

    results = []

    # Re-fetch DCA list fresh each time to keep loads updated
    for case in cases_df.to_dict(orient="records"):
        dcas = db_manager.get_all_dcas()
        allocation = allocate_single_case(case, dcas)
        allocation["default_probability"] = float(case.get("default_probability", 0.0))
        results.append(allocation)

    return pd.DataFrame(results)


if __name__ == "__main__":
    # Simple manual test
    df_results = allocate_portfolio()
    print(df_results.head())
