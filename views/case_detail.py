"""
FedEx DCA Platform - Case Detail View

Shows:
- Key case fields
- SLA status summary
- Recommended playbook
- Valid next statuses and status change controls
- Activity history
"""

from typing import Optional, Dict, Any, List
import time

import pandas as pd
import streamlit as st

from database import db_manager
from engine.workflow_engine import (
    get_valid_next_statuses,
    change_case_status,
    InvalidTransitionError,
)
from engine.sla_manager import get_case_sla_summary
from engine.playbook_engine import (
    assign_playbook,
    get_playbook,
    get_playbook_explanation,
    format_playbook_display,
)


def _get_case(case_id: int) -> Optional[Dict[str, Any]]:
    cases = db_manager.get_all_cases()
    for c in cases:
        if c["case_id"] == case_id:
            return c
    return None


def _load_activity(case_id: int) -> pd.DataFrame:
    logs: List[Dict[str, Any]] = db_manager.get_activity_for_case(case_id)
    if not logs:
        return pd.DataFrame()
    return pd.DataFrame(logs)


def _render_sla_badge(status: str) -> str:
    """Return a colored emoji/text badge for SLA status."""
    if status == "BREACHED":
        return "🔴 BREACHED"
    elif status == "AT_RISK":
        return "🟡 AT RISK"
    else:
        return "🟢 ON TIME"


def render(case_id: Optional[int]) -> None:
    if case_id is None:
        st.info("Select a case from the Case List to see details.")
        return

    case = _get_case(case_id)
    if not case:
        st.error(f"Case with ID {case_id} not found.")
        return

    # Generate unique key suffix using session state
    if "case_detail_render_count" not in st.session_state:
        st.session_state.case_detail_render_count = 0
    st.session_state.case_detail_render_count += 1
    key_suffix = f"{case_id}_{st.session_state.case_detail_render_count}"

    st.subheader(f"📁 Case #{case_id} - {case.get('customer_name')}")

    # Top summary
    col1, col2, col3 = st.columns(3)
    col1.metric("Amount Due", f"${case.get('amount_due', 0):,.0f}")
    col2.metric("Days Overdue", case.get("days_overdue", 0))
    col3.metric("Risk Score", f"{case.get('risk_score', 0):.1f}")

    col4, col5, col6 = st.columns(3)
    col4.metric("Risk Level", case.get("risk_level", "N/A"))
    col5.metric("Status", case.get("status", "NEW"))
    col6.metric("Assigned DCA", case.get("assigned_dca_id", "Unassigned"))

    st.markdown("---")

    # SLA Summary
    st.markdown("#### SLA Status")
    sla = get_case_sla_summary(case)

    sla_col1, sla_col2 = st.columns(2)
    with sla_col1:
        st.write("**First Contact SLA**")
        st.write(f"Due: {sla['first_contact_due'].strftime('%Y-%m-%d %H:%M')}")
        st.write(_render_sla_badge(sla["first_contact_status"]))

    with sla_col2:
        st.write("**Resolution SLA**")
        st.write(f"Due: {sla['resolution_due'].strftime('%Y-%m-%d %H:%M')}")
        st.write(_render_sla_badge(sla["resolution_status"]))

    st.markdown("---")

    # Recommended Playbook
    st.markdown("#### 📋 Recommended Collections Playbook")

    playbook_id = assign_playbook(case)
    playbook = get_playbook(playbook_id)
    explanation = get_playbook_explanation(case, playbook_id)

    if playbook:
        st.success(f"**Recommended:** {playbook['name']}")
        st.caption(explanation)

        with st.expander("📖 View Playbook Steps"):
            st.markdown(format_playbook_display(playbook))
    else:
        st.info("No playbook assigned yet.")

    st.markdown("---")

    # Behavior features
    st.markdown("#### Customer Behavior")
    behavior_cols = [
        "avg_days_to_pay",
        "past_delinquencies",
        "broken_ptp_count",
        "contact_response_rate",
    ]
    behavior_data = {k: case.get(k) for k in behavior_cols}
    st.json(behavior_data)

    st.markdown("---")

    # Status update controls
    st.markdown("#### Update Status")

    current_status = case.get("status", "NEW")
    valid_next = get_valid_next_statuses(current_status)

    if not valid_next:
        st.info("No valid next statuses from current state.")
    else:
        new_status = st.selectbox(
            "New Status",
            options=valid_next,
            key=f"status_select_{key_suffix}",
        )
        notes = st.text_input(
            "Notes (optional)", key=f"status_notes_{key_suffix}", value=""
        )
        if st.button("Update Status", key=f"update_status_{key_suffix}"):
            try:
                change_case_status(
                    case=case,
                    new_status=new_status,
                    user_role="MANAGER",
                    user_name="Demo Manager",
                    notes=notes,
                )
                st.success(f"Status updated from {current_status} to {new_status}.")
                st.rerun()
            except InvalidTransitionError as e:
                st.error(str(e))

    st.markdown("---")

    # Activity history
    st.markdown("#### Activity History")
    activity_df = _load_activity(case_id)
    if activity_df.empty:
        st.info("No activity logged for this case yet.")
    else:
        st.dataframe(
            activity_df[
                [
                    "created_at",
                    "user_role",
                    "user_name",
                    "action_type",
                    "old_status",
                    "new_status",
                    "notes",
                ]
            ].sort_values("created_at"),
            use_container_width=True,
        )
