"""
FedEx DCA Platform - DCA Queue ("My Queue")

Shows:
- Cases assigned to a selected DCA
- SLA countdown and status
- Recommended playbook
- Quick action buttons
"""

from datetime import datetime
from typing import List, Dict, Any, Optional

import pandas as pd
import streamlit as st

from database import db_manager
from engine.sla_manager import get_case_sla_summary
from engine.workflow_engine import (
    change_case_status,
    get_valid_next_statuses,
    InvalidTransitionError,
)
from engine.playbook_engine import assign_playbook, get_playbook


def _load_cases() -> List[Dict[str, Any]]:
    return db_manager.get_all_cases()


def _load_dcas() -> List[Dict[str, Any]]:
    return db_manager.get_all_dcas()


def _sla_badge_and_countdown(case: Dict[str, Any]) -> Dict[str, str]:
    """Return SLA status text and countdown for first contact SLA."""
    sla = get_case_sla_summary(case)
    fc_due = sla["first_contact_due"]
    status = sla["first_contact_status"]

    now = datetime.now()
    delta = fc_due - now
    hours = int(delta.total_seconds() // 3600)

    if delta.total_seconds() >= 0:
        countdown = f"{hours}h remaining"
    else:
        countdown = f"{abs(hours)}h overdue"

    if status == "BREACHED":
        badge = "🔴 Breached"
    elif status == "AT_RISK":
        badge = "🟡 At Risk"
    else:
        badge = "🟢 On Time"

    return {"badge": badge, "countdown": countdown}


def _log_activity(
    case_id: int,
    user_name: str,
    user_role: str,
    action_type: str,
    notes: str = "",
    contact_method: Optional[str] = None,
    contact_outcome: Optional[str] = None,
) -> None:
    activity = {
        "case_id": case_id,
        "user_role": user_role,
        "user_name": user_name,
        "action_type": action_type,
        "old_status": None,
        "new_status": None,
        "contact_method": contact_method,
        "contact_outcome": contact_outcome,
        "notes": notes,
        "ptp_date": None,
        "ptp_amount": None,
    }
    db_manager.log_activity(activity)


def render():
    st.subheader("🧾 My Queue (DCA View)")

    dcas = _load_dcas()
    cases = _load_cases()

    if not dcas or not cases:
        st.warning("No DCAs or cases found in the database.")
        return

    # DCA selector
    dca_options = {d["name"]: d["dca_id"] for d in dcas}
    selected_dca_name = st.selectbox(
        "Choose DCA (simulated login)",
        options=list(dca_options.keys()),
        index=0,
    )
    selected_dca_id = dca_options[selected_dca_name]

    st.markdown(
        f"Showing cases **assigned to {selected_dca_name} (ID {selected_dca_id})**."
    )

    # Filter cases for this DCA
    my_cases = [c for c in cases if c.get("assigned_dca_id") == selected_dca_id]

    if not my_cases:
        st.info("No cases assigned to this DCA yet.")
        return

    # Build DataFrame for display
    rows = []
    for c in my_cases:
        sla_info = _sla_badge_and_countdown(c)
        playbook_id = assign_playbook(c)
        playbook = get_playbook(playbook_id)
        playbook_name = playbook["name"] if playbook else "N/A"

        rows.append(
            {
                "case_id": c["case_id"],
                "customer_name": c.get("customer_name"),
                "amount_due": c.get("amount_due", 0.0),
                "days_overdue": c.get("days_overdue", 0),
                "risk_level": c.get("risk_level", ""),
                "status": c.get("status", ""),
                "playbook": playbook_name,
                "sla_status": sla_info["badge"],
                "sla_countdown": sla_info["countdown"],
            }
        )

    df = pd.DataFrame(rows)

    # Sorting controls
    sort_col = st.selectbox(
        "Sort by",
        options=[
            "urgency (amount x days)",
            "amount_due",
            "days_overdue",
            "risk_level",
            "sla_status",
        ],
        index=0,
    )

    if sort_col == "urgency (amount x days)":
        df["urgency"] = df["amount_due"] * (1 + df["days_overdue"] / 30.0)
        df = df.sort_values("urgency", ascending=False)
    elif sort_col in df.columns:
        df = df.sort_values(sort_col, ascending=False)

    # Format columns
    df_display = df.copy()
    df_display["amount_due"] = df_display["amount_due"].map(lambda x: f"${x:,.0f}")

    st.markdown("### Queue")
    st.dataframe(df_display, use_container_width=True, height=350)

    # Select a case for quick actions
    st.markdown("### Quick Actions on Selected Case")

    selected_case_id = st.selectbox(
        "Select case",
        options=df["case_id"].tolist(),
        index=0,
        key="dca_queue_case_select",
    )

    case = next(c for c in my_cases if c["case_id"] == selected_case_id)

    # Show playbook for selected case
    playbook_id = assign_playbook(case)
    playbook = get_playbook(playbook_id)

    if playbook:
        st.info(f"**Recommended Playbook:** {playbook['name']}")
        with st.expander("📖 View Steps"):
            from engine.playbook_engine import format_playbook_display

            st.markdown(format_playbook_display(playbook))

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        if st.button("☎ Log Contact", key="btn_log_contact"):
            _log_activity(
                case_id=selected_case_id,
                user_name=selected_dca_name,
                user_role="DCA_AGENT",
                action_type="CONTACT_ATTEMPT",
                notes="Contact attempt logged from My Queue.",
                contact_method="PHONE",
                contact_outcome="ATTEMPTED",
            )
            st.success("Contact attempt logged.")

    with col2:
        if st.button("✅ Mark as Contacted", key="btn_mark_contacted"):
            try:
                valid_next = get_valid_next_statuses(case.get("status", "NEW"))
                new_status = "IN_PROGRESS" if "IN_PROGRESS" in valid_next else case.get(
                    "status", "NEW"
                )
                if new_status != case.get("status"):
                    change_case_status(
                        case=case,
                        new_status=new_status,
                        user_role="DCA_AGENT",
                        user_name=selected_dca_name,
                        notes="Marked as contacted from My Queue.",
                    )
                else:
                    _log_activity(
                        case_id=selected_case_id,
                        user_name=selected_dca_name,
                        user_role="DCA_AGENT",
                        action_type="MARK_CONTACTED",
                        notes="Marked as contacted (status unchanged).",
                    )
                st.success("Case marked as contacted.")
            except InvalidTransitionError as e:
                st.error(str(e))

    with col3:
        if st.button("📅 Submit PTP", key="btn_submit_ptp"):
            _log_activity(
                case_id=selected_case_id,
                user_name=selected_dca_name,
                user_role="DCA_AGENT",
                action_type="PTP_SUBMITTED",
                notes="Promise to Pay submitted (mock).",
            )
            st.success("Promise to Pay logged (mock).")

    with col4:
        if st.button("⚠ Escalate", key="btn_escalate"):
            try:
                valid_next = get_valid_next_statuses(case.get("status", "NEW"))
                new_status = (
                    "ESCALATED"
                    if "ESCALATED" in valid_next
                    else case.get("status", "NEW")
                )
                if new_status != case.get("status"):
                    change_case_status(
                        case=case,
                        new_status=new_status,
                        user_role="DCA_AGENT",
                        user_name=selected_dca_name,
                        notes="Escalated from My Queue.",
                    )
                else:
                    _log_activity(
                        case_id=selected_case_id,
                        user_name=selected_dca_name,
                        user_role="DCA_AGENT",
                        action_type="ESCALATE_REQUEST",
                        notes="Escalation requested (status unchanged).",
                    )
                st.success("Escalation recorded.")
            except InvalidTransitionError as e:
                st.error(str(e))

    st.markdown(
        """
        **SLA Legend:**  
        - 🟢 On Time = comfortably before SLA breach  
        - 🟡 At Risk = close to SLA deadline  
        - 🔴 Breached = SLA deadline passed  
        """
    )

    st.markdown("---")

    with st.expander("ℹ️ About Playbooks"):
        st.markdown(
            """
            **Collections Playbooks** are pre-configured strategies that guide DCA agents through optimal collection workflows.
            
            Each playbook is automatically assigned based on:
            - Days overdue
            - Customer segment
            - Risk level
            - Past payment behavior
            
            **In production**, these playbooks would be continuously optimized based on historical outcomes showing which strategies work best for each customer type.
            """
        )
