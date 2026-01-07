"""
FedEx DCA Platform - Allocation Detail View

Shows:
- Full explainability of allocation decisions
- Match factor breakdown
- Historical parallels
- Alternative DCAs with rejection reasons
- Manual override capability
"""

from typing import Dict, Any, List, Optional

import streamlit as st
import pandas as pd

from database import db_manager
from engine.allocation_engine import rank_dcas_for_case
from engine.explainability import generate_explanation


def _load_cases() -> List[Dict[str, Any]]:
    return db_manager.get_all_cases()


def _load_dcas() -> List[Dict[str, Any]]:
    return db_manager.get_all_dcas()


def _get_case_by_id(case_id: int) -> Optional[Dict[str, Any]]:
    cases = _load_cases()
    for c in cases:
        if c["case_id"] == case_id:
            return c
    return None


def _format_score(score: float) -> str:
    """Format score as percentage."""
    return f"{score * 100:.1f}%"


def render():
    st.subheader("🔍 Allocation Detail & Explainability")

    cases = _load_cases()
    dcas = _load_dcas()

    if not cases:
        st.warning("No cases found in the database.")
        return

    if not dcas:
        st.warning("No DCAs found in the database.")
        return

    # Filter to only show allocated cases
    allocated_cases = [c for c in cases if c.get("assigned_dca_id") is not None]

    if not allocated_cases:
        st.info("No cases have been allocated yet. Go to Portfolio Dashboard and click 'Allocate Portfolio'.")
        return

    # Case selector
    case_options = {
        f"Case {c['case_id']} - {c.get('customer_name', 'Unknown')} (${c.get('amount_due', 0):,.0f})": c["case_id"]
        for c in allocated_cases
    }

    selected_case_label = st.selectbox(
        "Select a case to view allocation details",
        options=list(case_options.keys()),
        index=0,
    )
    selected_case_id = case_options[selected_case_label]

    case = _get_case_by_id(selected_case_id)
    if not case:
        st.error("Case not found.")
        return

    assigned_dca_id = case.get("assigned_dca_id")
    assigned_dca = next((d for d in dcas if d["dca_id"] == assigned_dca_id), None)

    if not assigned_dca:
        st.error("Assigned DCA not found.")
        return

    st.markdown("---")

    # Re-run allocation ranking for this case to get full details
    ranked = rank_dcas_for_case(case, dcas)

    if not ranked:
        st.error("Could not calculate allocation details.")
        return

    best_dca, best_components, best_score = ranked[0]

    # Build full allocation result structure for explainability
    allocation_result = {
        "case_id": case["case_id"],
        "assigned_dca_id": best_dca["dca_id"],
        "match_score": best_score,
        "components": best_components,
        "best_dca": best_dca,
        "ranked": ranked,
    }

    # Generate plain-English explanation
    explanation = generate_explanation(allocation_result)

    st.markdown("### 📋 Allocation Summary")
    st.success(
        f"**Case {case['case_id']}** was assigned to **{assigned_dca['name']}** "
        f"with match score: **{_format_score(best_score)}**"
    )

    st.markdown("---")

    # Plain-English Explanation
    st.markdown("### 🗣️ Why This DCA?")
    st.text(explanation)

    st.markdown("---")

    # Match Factor Breakdown
    st.markdown("### 📊 Match Factor Breakdown")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### Specialization Match")
        industry_fit = best_components["industry_fit"]
        region_fit = best_components["region_fit"]
        segment_fit = best_components["segment_fit"]

        st.metric("Industry Match", _format_score(industry_fit))
        st.caption(
            f"Case: {case.get('industry', 'N/A')} | "
            f"DCA Specializes: {best_dca.get('specialization_industry', 'N/A')}"
        )

        st.metric("Geography Match", _format_score(region_fit))
        st.caption(
            f"Case: {case.get('geography', 'N/A')} | "
            f"DCA Specializes: {best_dca.get('specialization_geography', 'N/A')}"
        )

        st.metric("Segment Match", _format_score(segment_fit))
        st.caption(
            f"Case: {case.get('segment', 'N/A')} | "
            f"DCA Specializes: {best_dca.get('specialization_segment', 'N/A')}"
        )

    with col2:
        st.markdown("#### Capacity & Performance")

        workload_penalty = best_components["workload_penalty"]
        current_load = best_dca.get("current_load", 0)
        max_capacity = best_dca.get("max_capacity", 1)
        workload_pct = (current_load / max_capacity) * 100 if max_capacity > 0 else 0

        st.metric("Workload", f"{workload_pct:.0f}%")
        st.caption(f"{current_load} / {max_capacity} cases assigned")

        success_rate = best_dca.get("base_success_rate", 0.0) * 100
        st.metric("Historical Success Rate", f"{success_rate:.1f}%")

        avg_days = best_dca.get("avg_days_to_recovery", 0)
        st.metric("Avg Days to Recovery", f"{avg_days:.0f} days")

    st.markdown("---")

    # Historical Parallel
    st.markdown("### 🔍 Historical Parallel")
    st.info(
        "In a production system, this section would show 1-2 similar past cases "
        "handled by this DCA with outcomes. For this prototype, historical data is limited."
    )

    # Simplified: show DCA's general stats
    st.markdown(
        f"**{best_dca['name']}** has historically recovered **{success_rate:.1f}%** "
        f"of cases in their specialization area, with an average resolution time of **{avg_days:.0f} days**."
    )

    st.markdown("---")

    # Top 3 Alternatives
    st.markdown("### 🤔 Why Not Others?")

    if len(ranked) > 1:
        alternatives = ranked[1:4]  # Top 3 alternatives

        alt_data = []
        for alt_dca, alt_comps, alt_score in alternatives:
            reasons = []
            if alt_comps["industry_fit"] < best_components["industry_fit"]:
                reasons.append("Lower industry match")
            if alt_comps["region_fit"] < best_components["region_fit"]:
                reasons.append("Weaker regional experience")
            if alt_comps["segment_fit"] < best_components["segment_fit"]:
                reasons.append("Less segment experience")
            if alt_comps["workload_penalty"] > best_components["workload_penalty"]:
                reasons.append("Higher workload")

            reason_text = ", ".join(reasons) if reasons else "Overall lower match score"

            alt_data.append(
                {
                    "DCA Name": alt_dca["name"],
                    "Match Score": _format_score(alt_score),
                    "Reason Ranked Lower": reason_text,
                }
            )

        alt_df = pd.DataFrame(alt_data)
        st.table(alt_df)
    else:
        st.info("No alternative DCAs to compare.")

    st.markdown("---")

    # Manual Override Option
    st.markdown("### ⚙️ Manual Override")
    st.warning("Use this to manually reassign the case to a different DCA.")

    override_dca_options = {d["name"]: d["dca_id"] for d in dcas}
    override_dca_name = st.selectbox(
        "Reassign to DCA",
        options=list(override_dca_options.keys()),
        index=list(override_dca_options.keys()).index(best_dca["name"])
        if best_dca["name"] in override_dca_options
        else 0,
    )
    override_reason = st.text_input("Reason for override", value="")

    if st.button("🔄 Apply Override"):
        if not override_reason.strip():
            st.error("Please provide a reason for the override.")
        else:
            new_dca_id = override_dca_options[override_dca_name]
            if new_dca_id == assigned_dca_id:
                st.info("Case is already assigned to this DCA.")
            else:
                # Update assignment
                db_manager.assign_case_to_dca(case_id=case["case_id"], dca_id=new_dca_id)

                # Update DCA loads
                db_manager.update_dca_load(
                    dca_id=assigned_dca_id,
                    new_load=(assigned_dca.get("current_load", 1) - 1),
                )

                new_dca = next(d for d in dcas if d["dca_id"] == new_dca_id)
                db_manager.update_dca_load(
                    dca_id=new_dca_id,
                    new_load=(new_dca.get("current_load", 0) + 1),
                )

                # Log activity
                activity = {
                    "case_id": case["case_id"],
                    "user_role": "MANAGER",
                    "user_name": "Demo Manager",
                    "action_type": "MANUAL_OVERRIDE",
                    "old_status": None,
                    "new_status": None,
                    "contact_method": None,
                    "contact_outcome": None,
                    "notes": f"Manually reassigned from {assigned_dca['name']} to {override_dca_name}. Reason: {override_reason}",
                    "ptp_date": None,
                    "ptp_amount": None,
                }
                db_manager.log_activity(activity)

                st.success(
                    f"Case reassigned to **{override_dca_name}**. Override reason logged."
                )
                st.rerun()
