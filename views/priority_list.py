"""
FedEx DCA Platform - Priority Action List View

Shows:
- Cases ranked by urgency (amount × risk × days overdue)
- SLA status
- Comprehensive filters
- Refresh capability
"""

from typing import List, Dict, Any

import pandas as pd
import streamlit as st

from database import db_manager
from engine.sla_manager import get_case_sla_summary


def _load_cases() -> List[Dict[str, Any]]:
    """Load all cases from database."""
    return db_manager.get_all_cases()


def _calculate_urgency_score(case: Dict[str, Any]) -> float:
    """
    Calculate urgency score for prioritization.
    
    Formula: (Amount × Days Overdue × Risk Multiplier) / 1000
    """
    amount = case.get("amount_due", 0)
    days = case.get("days_overdue", 0)
    risk_level = case.get("risk_level", "Medium")
    
    risk_multiplier = {
        "Low": 1.0,
        "Medium": 1.5,
        "High": 2.0,
        "Critical": 3.0,
    }.get(risk_level, 1.5)
    
    return (amount * days * risk_multiplier) / 1000


def render():
   
    st.markdown(
        """
        Cases ranked by **urgency score**: Amount × Days Overdue × Risk Multiplier.  
        These are the accounts that need immediate attention today.
        """
    )
    
    st.markdown("---")
    
    # Load cases
    cases = _load_cases()
    
    if not cases:
        st.warning("No cases found. Load demo data from Portfolio Dashboard.")
        st.markdown("**Steps:**")
        st.markdown("1. Go to Portfolio Dashboard")
        st.markdown("2. Click '🔄 Load Fresh Demo Data'")
        st.markdown("3. Come back here and click 'Refresh'")
        return
    
    # Calculate urgency scores and SLA status for all cases
    for case in cases:
        case["urgency_score"] = _calculate_urgency_score(case)
        
        # Get SLA status
        try:
            sla = get_case_sla_summary(case)
            case["sla_status"] = sla["first_contact_status"]
            case["sla_due"] = sla["first_contact_due"]
        except:
            case["sla_status"] = "ON_TIME"
            case["sla_due"] = None
    
    # Convert to DataFrame
    df = pd.DataFrame(cases)
    
    # Show data loaded count
    st.info(f"📊 Loaded **{len(df)}** cases from database")
    
    st.markdown("---")
    
    # Filter section
    st.markdown("### 🔍 Filters")
    
    filter_col1, filter_col2, filter_col3, filter_col4 = st.columns(4)
    
    with filter_col1:
        risk_options = ["All"] + sorted(df["risk_level"].unique().tolist())
        risk_filter = st.multiselect(
            "Risk Level",
            options=risk_options,
            default=["All"],
            help="Filter by risk level"
        )
    
    with filter_col2:
        status_options = ["All"] + sorted(df["status"].unique().tolist())
        status_filter = st.multiselect(
            "Status",
            options=status_options,
            default=["All"],
            help="Filter by case status"
        )
    
    with filter_col3:
        sla_filter = st.multiselect(
            "SLA Status",
            options=["All", "ON_TIME", "AT_RISK", "BREACHED"],
            default=["All"],
            help="Filter by SLA status"
        )
    
    with filter_col4:
        # Min amount filter
        min_amount = st.number_input(
            "Min Amount ($)",
            min_value=0,
            max_value=int(df["amount_due"].max()),
            value=0,
            step=10000,
            help="Show cases with amount >= this value"
        )
    
    # Apply filters
    df_filtered = df.copy()
    
    # Risk filter
    if "All" not in risk_filter and len(risk_filter) > 0:
        df_filtered = df_filtered[df_filtered["risk_level"].isin(risk_filter)]
    
    # Status filter
    if "All" not in status_filter and len(status_filter) > 0:
        df_filtered = df_filtered[df_filtered["status"].isin(status_filter)]
    
    # SLA filter
    if "All" not in sla_filter and len(sla_filter) > 0:
        df_filtered = df_filtered[df_filtered["sla_status"].isin(sla_filter)]
    
    # Amount filter
    if min_amount > 0:
        df_filtered = df_filtered[df_filtered["amount_due"] >= min_amount]
    
    # Exclude resolved/closed cases by default
    df_filtered = df_filtered[~df_filtered["status"].isin(["RESOLVED", "CLOSED", "WRITTEN_OFF"])]
    
    if df_filtered.empty:
        st.warning("No cases match the current filters. Try adjusting your filter criteria.")
        return
    
    # Sort by urgency score (highest first)
    df_filtered = df_filtered.sort_values("urgency_score", ascending=False)
    
    st.markdown("---")
    
    # Display priority cases
    st.markdown(f"### 🔥 Top Priority Cases ({len(df_filtered)} cases)")
    
    # Show top 30 cases
    display_df = df_filtered[[
        "case_id",
        "customer_name",
        "amount_due",
        "days_overdue",
        "risk_level",
        "status",
        "urgency_score",
        "sla_status",
        "assigned_dca_id",
    ]].head(30).copy()
    
    # Format columns for display
    display_df["amount_due"] = display_df["amount_due"].apply(lambda x: f"${x:,.0f}")
    display_df["urgency_score"] = display_df["urgency_score"].apply(lambda x: f"{x:,.0f}")
    display_df["assigned_dca_id"] = display_df["assigned_dca_id"].fillna("Unassigned")
    
    # Rename columns for better readability
    display_df.columns = [
        "Case ID",
        "Customer",
        "Amount Due",
        "Days Overdue",
        "Risk",
        "Status",
        "Urgency Score",
        "SLA Status",
        "Assigned DCA",
    ]
    
    # Display the table
    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        height=600,
    )
    
    st.markdown("---")
    
    # Summary statistics
    st.markdown("### 📊 Priority Summary")
    
    summary_col1, summary_col2, summary_col3, summary_col4 = st.columns(4)
    
    summary_col1.metric(
        "Total Priority Cases",
        len(df_filtered)
    )
    
    breached_count = len(df_filtered[df_filtered["sla_status"] == "BREACHED"])
    summary_col2.metric(
        "SLA Breached",
        breached_count,
        delta="Urgent" if breached_count > 0 else None,
        delta_color="inverse" if breached_count > 0 else "off"
    )
    
    critical_count = len(df_filtered[df_filtered["risk_level"] == "Critical"])
    summary_col3.metric(
        "Critical Risk",
        critical_count
    )
    
    total_at_risk = df_filtered["amount_due"].sum()
    summary_col4.metric(
        "Total Amount at Risk",
        f"${total_at_risk:,.0f}"
    )
    
    st.markdown("---")
    
    # Action recommendations
    st.markdown("### 💡 Recommended Actions")
    
    # Breached SLA cases
    breached = df_filtered[df_filtered["sla_status"] == "BREACHED"]
    if not breached.empty:
        st.error(
            f"⚠️ **{len(breached)} cases have breached first-contact SLA**  \n"
            f"Total amount: **${breached['amount_due'].sum():,.0f}**  \n"
            f"Immediate escalation required for these accounts."
        )
        
        # Show top 5 breached cases
        with st.expander(f"View {min(5, len(breached))} Highest Breached Cases"):
            breached_display = breached.head(5)[[
                "case_id", "customer_name", "amount_due", "days_overdue"
            ]].copy()
            breached_display["amount_due"] = breached_display["amount_due"].apply(lambda x: f"${x:,.0f}")
            breached_display.columns = ["Case ID", "Customer", "Amount", "Days Overdue"]
            st.dataframe(breached_display, use_container_width=True, hide_index=True)
    
    # Critical high-value cases
    critical_high_value = df_filtered[
        (df_filtered["risk_level"] == "Critical") & 
        (df_filtered["amount_due"] > 100000)
    ]
    if not critical_high_value.empty:
        st.warning(
            f"⚠️ **{len(critical_high_value)} critical cases over $100K**  \n"
            f"Total amount: **${critical_high_value['amount_due'].sum():,.0f}**  \n"
            f"Consider senior management escalation for these strategic accounts."
        )
    
    # Unassigned cases
    unassigned = df_filtered[df_filtered["assigned_dca_id"].isna()]
    if not unassigned.empty:
        st.info(
            f"ℹ️ **{len(unassigned)} cases are unassigned**  \n"
            f"Total amount: **${unassigned['amount_due'].sum():,.0f}**  \n"
            f"Go to Portfolio Dashboard and click '🚀 Allocate Portfolio'."
        )
    
    # At risk SLA cases
    at_risk = df_filtered[df_filtered["sla_status"] == "AT_RISK"]
    if not at_risk.empty:
        st.warning(
            f"⏰ **{len(at_risk)} cases are at risk of SLA breach**  \n"
            f"These cases need immediate DCA contact to avoid breach."
        )
    
    st.markdown("---")
    
    # Risk distribution in filtered data
    st.markdown("### 📈 Filtered Portfolio Analysis")
    
    analysis_col1, analysis_col2 = st.columns(2)
    
    with analysis_col1:
        st.markdown("#### Risk Distribution")
        risk_dist = df_filtered["risk_level"].value_counts()
        risk_dist_df = pd.DataFrame({
            "Risk Level": risk_dist.index,
            "Count": risk_dist.values,
            "Amount": df_filtered.groupby("risk_level")["amount_due"].sum().values
        })
        risk_dist_df["Amount"] = risk_dist_df["Amount"].apply(lambda x: f"${x:,.0f}")
        st.dataframe(risk_dist_df, use_container_width=True, hide_index=True)
    
    with analysis_col2:
        st.markdown("#### Status Distribution")
        status_dist = df_filtered["status"].value_counts()
        status_dist_df = pd.DataFrame({
            "Status": status_dist.index,
            "Count": status_dist.values,
        })
        st.dataframe(status_dist_df, use_container_width=True, hide_index=True)
    
    st.markdown("---")
    
    # Methodology explanation
    with st.expander("💡 How Priority Scoring Works"):
        st.markdown(
            """
            ### Urgency Score Formula
            
            ```
            Urgency = (Amount Due × Days Overdue × Risk Multiplier) / 1000
            ```
            
            ### Risk Multipliers
            - **Low:** 1.0x
            - **Medium:** 1.5x
            - **High:** 2.0x
            - **Critical:** 3.0x
            
            ### Example Calculations
            
            **Case 1: High Priority**
            - Amount: $200,000
            - Days Overdue: 120
            - Risk: Critical (3.0x)
            - **Urgency = (200,000 × 120 × 3.0) / 1000 = 72,000**
            
            **Case 2: Medium Priority**
            - Amount: $50,000
            - Days Overdue: 45
            - Risk: Medium (1.5x)
            - **Urgency = (50,000 × 45 × 1.5) / 1000 = 3,375**
            
            **Case 3: Low Priority**
            - Amount: $10,000
            - Days Overdue: 15
            - Risk: Low (1.0x)
            - **Urgency = (10,000 × 15 × 1.0) / 1000 = 150**
            
            ### Why This Works
            
            This formula ensures that:
            1. **High-value accounts** get prioritized (larger amounts = higher score)
            2. **Aging matters** (more days overdue = higher score)
            3. **Risk is factored** (higher risk = higher multiplier)
            4. **Balance is maintained** (not just amount, not just age)
            
            ### In Production
            
            With FedEx's historical data, this would be enhanced with:
            - **ML-predicted recovery probability** (lower probability = higher priority)
            - **Customer relationship value** (strategic customers weighted higher)
            - **DCA success rate by customer type** (assign to best-fit DCA)
            - **Seasonal patterns** (industry-specific payment cycles)
            """
        )
