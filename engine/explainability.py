"""
FedEx DCA Platform - Allocation Explainability

Responsible for:
- Turning allocation scores into plain-English explanations
- Listing top alternatives and why they ranked lower
"""

from typing import Dict, Any, List, Tuple


def format_percentage(value: float) -> str:
    return f"{value * 100:.0f}%"


def generate_explanation(allocation_result: Dict[str, Any]) -> str:
    """
    Build a human-readable explanation string for a single allocation.

    Expects allocation_result from allocation_engine.allocate_single_case:
    {
        "case_id": ...,
        "assigned_dca_id": ...,
        "match_score": ...,
        "components": {...},
        "best_dca": {...},
        "ranked": [(dca, comps, score), ...]
    }
    """
    best_dca = allocation_result["best_dca"]
    comps = allocation_result["components"]
    match_score = allocation_result["match_score"]

    lines: List[str] = []

    lines.append(
        f"ASSIGNMENT: {best_dca['name']} (DCA ID {best_dca['dca_id']}) "
        f"with overall match score {match_score:.2f}."
    )

    # Matching factors
    lines.append("\nMATCHING FACTORS:")
    lines.append(
        f"- Industry fit: {comps['industry_fit']:.2f} vs specialization {best_dca.get('specialization_industry')}"
    )
    lines.append(
        f"- Geography fit: {comps['region_fit']:.2f} vs specialization {best_dca.get('specialization_geography')}"
    )
    lines.append(
        f"- Segment fit: {comps['segment_fit']:.2f} vs specialization {best_dca.get('specialization_segment')}"
    )
    lines.append(
        f"- Workload penalty: {comps['workload_penalty']:.2f} "
        f"(current load {best_dca.get('current_load')}/{best_dca.get('max_capacity')})"
    )

    success_rate = best_dca.get("base_success_rate", 0.0)
    avg_days = best_dca.get("avg_days_to_recovery", 0.0)
    lines.append(
        f"\nHISTORICAL PERFORMANCE: This DCA recovers about {format_percentage(success_rate)} "
        f"of similar cases in ~{avg_days:.0f} days."
    )

    # Alternatives
    ranked: List[Tuple[Dict[str, Any], Dict[str, float], float]] = allocation_result["ranked"]
    if len(ranked) > 1:
        lines.append("\nWHY NOT OTHERS?")
        for alt_dca, alt_comps, alt_score in ranked[1:4]:  # top 3 alternatives
            reasons = []
            if alt_comps["industry_fit"] < comps["industry_fit"]:
                reasons.append("lower industry fit")
            if alt_comps["region_fit"] < comps["region_fit"]:
                reasons.append("weaker regional experience")
            if alt_comps["segment_fit"] < comps["segment_fit"]:
                reasons.append("less segment experience")
            if alt_comps["workload_penalty"] > comps["workload_penalty"]:
                reasons.append("higher workload")

            reason_text = ", ".join(reasons) if reasons else "overall lower match score"

            lines.append(
                f"- {alt_dca['name']} (score {alt_score:.2f}) ranked lower due to {reason_text}."
            )

    return "\n".join(lines)
