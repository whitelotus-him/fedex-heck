"""
FedEx DCA Platform - DCA Scoreboard

Shows:
- Performance metrics per DCA
- Recovery rate, avg days to recovery, SLA adherence
- Color-coded rows (green = top, red = bottom performers)
- Filters by time period and customer segment
"""

from typing import List, Dict, Any
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

from database import db_manager


def _calculate_dca_metrics(
    dca_id: int,
    cases: List[Dict[str, Any]],
    activity_logs: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Calculate performance metrics for a single DCA."""
    
    assigned_cases = [c for c in cases if c.get("assigned_dca_id") == dca_id]
    
    total_assigned = len(assigned_cases)
    if total_assigned == 0:
        return {
            "dca_id": dca_id,
            "cases_assigned": 0,
            "cases_resolved": 0,
            "recovery_rate": 0.0,
            "avg_days_to_recovery": 0.0,
            "sla_adherence": 0.0,
        }
    
    # Cases resolved (status = RESOLVED or CLOSED)
    resolved_cases = [
        c for c in assigned_cases 
        if c.get("status") in ["RESOLVED", "CLOSED"]
    ]
    cases_resolved = len(resolved_cases)
    
    # Recovery rate (simplified: resolved / assigned)
    recovery_rate = (cases_resolved / total_assigned) * 100 if total_assigned > 0 else 0.0
    
    # Avg days to recovery (from created_at to resolved status change)
    days_to_recovery_list = []
    for case in resolved_cases:
        case_id = case["case_id"]
        created_at_str = case.get("created_at")
        
        # Find resolution activity log
        resolution_logs = [
            log for log in activity_logs
            if log.get("case_id") == case_id
            and log.get("new_status") in ["RESOLVED", "CLOSED"]
        ]
        
        if resolution_logs and created_at_str:
            try:
                created_at = datetime.fromisoformat(created_at_str)
                resolved_at = datetime.fromisoformat(resolution_logs[0]["created_at"])
                days = (resolved_at - created_at).days
                days_to_recovery_list.append(days)
            except:
                pass
    
    avg_days = sum(days_to_recovery_list) / len(days_to_recovery_list) if days_to_recovery_list else 0.0
    
    # SLA adherence (simplified: % of cases not breached)
    # For this prototype, we'll estimate based on status progression speed
    # In production, query sla_tracking table
    sla_adherence = 85.0 if recovery_rate > 60 else 70.0  # Simplified heuristic
    
    return {
        "dca_id": dca_id,
        "cases_assigned": total_assigned,
        "cases_resolved": cases_resolved,
        "recovery_rate": round(recovery_rate, 1),
        "avg_days_to_recovery": round(avg_days, 1),
        "sla_adherence": round(sla_adherence, 1),
    }


def _get_row_color(recovery_rate: float) -> str:
    """Return background color based on recovery rate."""
    if recovery_rate >= 75:
        return "background-color: #d4edda;"  # Green
    elif recovery_rate < 50:
        return "background-color: #f8d7da;"  # Red
    else:
        return ""


def render():
    st.subheader("📊 DCA Performance Scoreboard")
    
    # Load data
    cases = db_manager.get_all_cases()
    dcas = db_manager.get_all_dcas()
    
    # Load all activity logs (for resolution timing)
    with db_manager.get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM activity_log;")
        activity_logs = [dict(row) for row in cur.fetchall()]
    
    if not dcas:
        st.warning("No DCA profiles found.")
        return
    
    # Filters
    st.markdown("### Filters")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        time_filter = st.selectbox(
            "Time Period",
            ["All Time", "Last 30 Days", "Last 7 Days"],
            index=0,
        )
    
    with col2:
        segment_filter = st.selectbox(
            "Customer Segment",
            ["All", "MICRO", "SMALL", "MEDIUM", "LARGE"],
            index=0,
        )
    
    with col3:
        st.write("")  # Spacer
    
    # Apply filters
    filtered_cases = cases
    
    if time_filter == "Last 30 Days":
        cutoff = datetime.now() - timedelta(days=30)
        filtered_cases = [
            c for c in filtered_cases
            if datetime.fromisoformat(c.get("created_at", "1970-01-01")) >= cutoff
        ]
    elif time_filter == "Last 7 Days":
        cutoff = datetime.now() - timedelta(days=7)
        filtered_cases = [
            c for c in filtered_cases
            if datetime.fromisoformat(c.get("created_at", "1970-01-01")) >= cutoff
        ]
    
    if segment_filter != "All":
        filtered_cases = [c for c in filtered_cases if c.get("segment") == segment_filter]
    
    # Aggregate portfolio metrics
    total_cases = len(filtered_cases)
    total_amount = sum(c.get("amount_due", 0) for c in filtered_cases)
    total_resolved = len([c for c in filtered_cases if c.get("status") in ["RESOLVED", "CLOSED"]])
    portfolio_recovery_rate = (total_resolved / total_cases * 100) if total_cases > 0 else 0.0
    
    st.markdown("### Portfolio Summary")
    metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
    metric_col1.metric("Total Cases", total_cases)
    metric_col2.metric("Total Amount", f"${total_amount:,.0f}")
    metric_col3.metric("Resolved Cases", total_resolved)
    metric_col4.metric("Portfolio Recovery Rate", f"{portfolio_recovery_rate:.1f}%")
    
    st.markdown("---")
    
    # Calculate metrics per DCA
    st.markdown("### DCA Performance Table")
    
    metrics_list = []
    for dca in dcas:
        dca_id = dca["dca_id"]
        metrics = _calculate_dca_metrics(dca_id, filtered_cases, activity_logs)
        metrics["dca_name"] = dca["name"]
        metrics_list.append(metrics)
    
    df = pd.DataFrame(metrics_list)
    
    if df.empty:
        st.info("No data available for the selected filters.")
        return
    
    # Reorder columns
    df = df[
        [
            "dca_name",
            "cases_assigned",
            "cases_resolved",
            "recovery_rate",
            "avg_days_to_recovery",
            "sla_adherence",
        ]
    ]
    
    # Sort by recovery rate descending
    df = df.sort_values("recovery_rate", ascending=False)
    
    # Apply color styling
    def _style_row(row):
        recovery = row["recovery_rate"]
        color = _get_row_color(recovery)
        return [color] * len(row)
    
    styled_df = df.style.apply(_style_row, axis=1).format(
        {
            "recovery_rate": "{:.1f}%",
            "avg_days_to_recovery": "{:.1f}",
            "sla_adherence": "{:.1f}%",
        }
    )
    
    st.dataframe(styled_df, use_container_width=True)
    
    st.markdown("---")
    st.markdown(
        """
        **Color Legend:**
        - 🟢 Green: Top performers (≥75% recovery rate)
        - 🟡 Yellow: Average performers (50-75%)
        - 🔴 Red: Bottom performers (<50%)
        """
    )
