"""
FedEx DCA Platform - Audit Trail View

Shows:
- Complete audit log of all system activities
- Filters by case, user, action type, date range
- Search functionality
- Export to CSV
- Case-specific drill-down view
"""

from typing import List, Dict, Any
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

from database import db_manager


def _load_all_activity() -> List[Dict[str, Any]]:
    """Load all activity log entries."""
    with db_manager.get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT * FROM activity_log 
            ORDER BY created_at DESC;
            """
        )
        return [dict(row) for row in cur.fetchall()]


def _load_cases() -> List[Dict[str, Any]]:
    return db_manager.get_all_cases()


def _export_to_csv(df: pd.DataFrame) -> str:
    """Convert DataFrame to CSV string."""
    return df.to_csv(index=False)


def render():
    st.subheader("📜 Complete Audit Trail")

    activity_logs = _load_all_activity()

    if not activity_logs:
        st.info("No activity logged yet. Perform some actions in the system to see audit entries.")
        return

    df_full = pd.DataFrame(activity_logs)

    # Display total count
    st.metric("Total Audit Entries", len(df_full))

    st.markdown("---")

    # Filters Section
    st.markdown("### 🔍 Filters")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        # Case ID filter
        case_ids = sorted(df_full["case_id"].dropna().unique().tolist())
        case_filter = st.multiselect(
            "Case ID",
            options=["All"] + [int(c) for c in case_ids],
            default=["All"],
        )

    with col2:
        # User filter
        users = sorted(df_full["user_name"].dropna().unique().tolist())
        user_filter = st.multiselect(
            "User",
            options=["All"] + users,
            default=["All"],
        )

    with col3:
        # Action type filter
        action_types = sorted(df_full["action_type"].dropna().unique().tolist())
        action_filter = st.multiselect(
            "Action Type",
            options=["All"] + action_types,
            default=["All"],
        )

    with col4:
        # Date range filter
        date_filter = st.selectbox(
            "Date Range",
            options=["All Time", "Last 24 Hours", "Last 7 Days", "Last 30 Days"],
            index=0,
        )

    # Search box
    search_term = st.text_input(
        "🔎 Search in Notes",
        placeholder="Enter keywords to search in notes field...",
    )

    st.markdown("---")

    # Apply filters
    df_filtered = df_full.copy()

    if "All" not in case_filter:
        df_filtered = df_filtered[df_filtered["case_id"].isin(case_filter)]

    if "All" not in user_filter:
        df_filtered = df_filtered[df_filtered["user_name"].isin(user_filter)]

    if "All" not in action_filter:
        df_filtered = df_filtered[df_filtered["action_type"].isin(action_filter)]

    # Date range filter
    if date_filter != "All Time":
        now = datetime.now()
        if date_filter == "Last 24 Hours":
            cutoff = now - timedelta(hours=24)
        elif date_filter == "Last 7 Days":
            cutoff = now - timedelta(days=7)
        elif date_filter == "Last 30 Days":
            cutoff = now - timedelta(days=30)
        else:
            cutoff = datetime(1970, 1, 1)

        df_filtered["created_at_dt"] = pd.to_datetime(
            df_filtered["created_at"], errors="coerce"
        )
        df_filtered = df_filtered[df_filtered["created_at_dt"] >= cutoff]

    # Search filter
    if search_term.strip():
        df_filtered = df_filtered[
            df_filtered["notes"].str.contains(search_term, case=False, na=False)
        ]

    if df_filtered.empty:
        st.info("No audit entries match the current filters.")
        return

    st.markdown(f"### 📋 Audit Log ({len(df_filtered)} entries)")

    # Display columns
    display_cols = [
        "activity_id",
        "created_at",
        "case_id",
        "user_role",
        "user_name",
        "action_type",
        "old_status",
        "new_status",
        "contact_method",
        "contact_outcome",
        "notes",
    ]
    display_cols = [c for c in display_cols if c in df_filtered.columns]

    st.dataframe(
        df_filtered[display_cols].sort_values("created_at", ascending=False),
        use_container_width=True,
        height=400,
    )

    st.markdown("---")

    # Export Section
    st.markdown("### 💾 Export Filtered Results")

    csv_data = _export_to_csv(df_filtered[display_cols])

    st.download_button(
        label="⬇️ Download as CSV",
        data=csv_data,
        file_name=f"audit_trail_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv",
    )

    st.markdown("---")

    # Case-Specific Drill-Down
    st.markdown("### 🔍 Case-Specific History")

    cases = _load_cases()
    case_options = {
        f"Case {c['case_id']} - {c.get('customer_name', 'Unknown')}": c["case_id"]
        for c in cases
    }

    if case_options:
        selected_case_label = st.selectbox(
            "Select a case to view its complete history",
            options=["-- Select --"] + list(case_options.keys()),
            index=0,
        )

        if selected_case_label != "-- Select --":
            selected_case_id = case_options[selected_case_label]

            case_history = df_full[df_full["case_id"] == selected_case_id].sort_values(
                "created_at"
            )

            if case_history.empty:
                st.info(f"No activity logged for Case {selected_case_id} yet.")
            else:
                st.markdown(f"#### Timeline for Case {selected_case_id}")

                # Show as a timeline
                for _, row in case_history.iterrows():
                    timestamp = row["created_at"]
                    user = row["user_name"]
                    action = row["action_type"]
                    notes = row.get("notes", "")

                    # Build description
                    desc_parts = [f"**{action}**"]

                    if row.get("old_status") and row.get("new_status"):
                        desc_parts.append(
                            f"Status: {row['old_status']} → {row['new_status']}"
                        )

                    if row.get("contact_method"):
                        desc_parts.append(f"Method: {row['contact_method']}")

                    if row.get("contact_outcome"):
                        desc_parts.append(f"Outcome: {row['contact_outcome']}")

                    if notes:
                        desc_parts.append(f"_{notes}_")

                    desc = " | ".join(desc_parts)

                    st.markdown(f"- **{timestamp}** — {user} ({row['user_role']})")
                    st.markdown(f"  {desc}")

    st.markdown("---")

    # About this view - moved to bottom, collapsed by default
    with st.expander("ℹ️ About Audit Trail"):
        st.markdown(
            """
            This view provides a **complete, immutable audit log** of all actions taken in the system.  
            Every assignment, status change, contact attempt, and override is recorded with:
            - Timestamp
            - User/Role
            - Action type
            - Old → New values
            - Notes/Reason
            
            ### Demo Compliance Story
            
            **Example Dispute Resolution:**
            
            _If a customer disputes a collection action, we can reconstruct the complete timeline:_
            
            1. **Case Created:** Jan 4, 10:00 AM → Invoice overdue, imported from AR system
            2. **Risk Scored:** Jan 4, 10:15 AM → Assigned risk level "High" based on behavior
            3. **Allocated to DCA:** Jan 4, 10:30 AM → Matched to DCA-Alpha, logged reasoning
            4. **First Contact Attempt:** Jan 4, 3:15 PM → Phone call, customer unavailable
            5. **Second Contact:** Jan 5, 10:00 AM → Email sent with payment plan
            6. **Promise Made:** Jan 5, 2:00 PM → Customer promised $10K by Jan 15
            7. **Payment Received:** Jan 10, 11:45 AM → Payment confirmed, case resolved
            
            **Every step is timestamped, attributed, and auditable.**  
            This meets FDCPA compliance requirements and protects FedEx in disputes.
            """
        )
