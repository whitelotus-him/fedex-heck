"""
FedEx DCA Platform - Allocation Engine
Intelligent case-to-DCA matching with explainability
"""

from typing import Dict, List, Any
from config import ALLOCATION_WEIGHTS
from database import db_manager


def _compute_match_score(components: Dict[str, float]) -> float:
    """Compute weighted match score from components."""
    score = 0.0
    score += components.get("industry_fit", 0) * ALLOCATION_WEIGHTS.get("industry_fit", 0.25)
    score += components.get("geography_fit", 0) * ALLOCATION_WEIGHTS.get("geography_fit", 0.20)
    score += components.get("segment_fit", 0) * ALLOCATION_WEIGHTS.get("segment_fit", 0.15)
    score += components.get("workload_balance", 0) * ALLOCATION_WEIGHTS.get("workload_balance", 0.20)
    score += components.get("success_rate", 0) * ALLOCATION_WEIGHTS.get("success_rate", 0.20)
    return score


def _compute_match_components(case: Dict[str, Any], dca: Dict[str, Any]) -> Dict[str, float]:
    """Compute individual matching components between case and DCA."""
    components = {}
    
    # Industry fit (1.0 if match, 0.5 if DCA has no specialization, 0.0 otherwise)
    if dca.get("specialization_industry"):
        components["industry_fit"] = 1.0 if case.get("industry") == dca["specialization_industry"] else 0.0
    else:
        components["industry_fit"] = 0.5  # Generalist
    
    # Geography fit
    if dca.get("specialization_geography"):
        components["geography_fit"] = 1.0 if case.get("geography") == dca["specialization_geography"] else 0.0
    else:
        components["geography_fit"] = 0.5  # Generalist
    
    # Segment fit
    if dca.get("specialization_segment"):
        components["segment_fit"] = 1.0 if case.get("segment") == dca["specialization_segment"] else 0.0
    else:
        components["segment_fit"] = 0.5  # Generalist
    
    # Workload balance (1.0 if under 50% capacity, scales down to 0.0 at 100%)
    current_load = dca.get("current_load", 0)
    max_capacity = dca.get("max_capacity", 10)
    if max_capacity > 0:
        load_ratio = current_load / max_capacity
        components["workload_balance"] = max(0.0, 1.0 - load_ratio)
    else:
        components["workload_balance"] = 0.0
    
    # Success rate (normalized)
    components["success_rate"] = dca.get("base_success_rate", 0.7)
    
    return components


def rank_dcas_for_case(case: Dict[str, Any], dcas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Rank all DCAs for a given case with explainability."""
    rankings = []
    
    for dca in dcas:
        components = _compute_match_components(case, dca)
        score = _compute_match_score(components)
        
        rankings.append({
            "dca_id": dca["dca_id"],
            "dca_name": dca["name"],
            "score": score,
            "components": components,
            "current_load": dca.get("current_load", 0),
            "max_capacity": dca.get("max_capacity", 10),
        })
    
    # Sort by score descending
    rankings.sort(key=lambda x: x["score"], reverse=True)
    return rankings


def allocate_single_case(case: Dict[str, Any], dcas: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Allocate a single case to the best-fit DCA."""
    ranked = rank_dcas_for_case(case, dcas)
    
    if not ranked:
        return {
            "case_id": case["case_id"],
            "assigned_dca_id": None,
            "assigned_dca_name": None,
            "match_score": 0.0,
            "explanation": "No DCAs available",
            "alternatives": []
        }
    
    # Get top match
    top_match = ranked[0]
    
    # Check capacity
    if top_match["current_load"] >= top_match["max_capacity"]:
        explanation = f"{top_match['dca_name']} (top match) is at capacity. Finding alternative..."
        
        # Find first DCA with capacity
        for alt in ranked[1:]:
            if alt["current_load"] < alt["max_capacity"]:
                return {
                    "case_id": case["case_id"],
                    "assigned_dca_id": alt["dca_id"],
                    "assigned_dca_name": alt["dca_name"],
                    "match_score": alt["score"],
                    "explanation": f"Assigned to {alt['dca_name']} (alternative - top match at capacity)",
                    "alternatives": ranked[:5]
                }
        
        # No DCA has capacity
        return {
            "case_id": case["case_id"],
            "assigned_dca_id": None,
            "assigned_dca_name": None,
            "match_score": 0.0,
            "explanation": "All DCAs at capacity",
            "alternatives": ranked[:5]
        }
    
    # Assign to top match
    return {
        "case_id": case["case_id"],
        "assigned_dca_id": top_match["dca_id"],
        "assigned_dca_name": top_match["dca_name"],
        "match_score": top_match["score"],
        "explanation": f"Best match: {top_match['dca_name']} (score: {top_match['score']:.2f})",
        "alternatives": ranked[:5]
    }


def allocate_portfolio() -> List[Dict[str, Any]]:
    """Allocate all unassigned cases to DCAs."""
    # Get unassigned cases
    cases = db_manager.get_all_cases()
    unassigned = [c for c in cases if c.get("status") == "NEW" and not c.get("assigned_dca_id")]
    
    # Get all DCAs
    dcas = db_manager.get_all_dcas()
    
    if not dcas:
        return []
    
    results = []
    for case in unassigned:
        allocation = allocate_single_case(case, dcas)
        
        # Update database if successfully assigned
        if allocation["assigned_dca_id"]:
            db_manager.assign_case_to_dca(
                case["case_id"],
                allocation["assigned_dca_id"]
            )
        
        results.append(allocation)
    
    return results


def get_allocation_explanation(case_id: int) -> Dict[str, Any]:
    """Get detailed allocation explanation for a specific case."""
    case = db_manager.get_case_by_id(case_id)
    if not case:
        return {"error": "Case not found"}
    
    dcas = db_manager.get_all_dcas()
    if not dcas:
        return {"error": "No DCAs available"}
    
    ranked = rank_dcas_for_case(case, dcas)
    
    return {
        "case_id": case_id,
        "case_details": {
            "customer_name": case.get("customer_name"),
            "amount_due": case.get("amount_due"),
            "industry": case.get("industry"),
            "geography": case.get("geography"),
            "segment": case.get("segment"),
        },
        "rankings": ranked,
        "current_assignment": {
            "dca_id": case.get("assigned_dca_id"),
            "status": case.get("status"),
        }
    }
