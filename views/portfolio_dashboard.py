"""
FedEx DCA Platform - Portfolio Dashboard View

Shows:
- Portfolio overview metrics
- Risk distribution
- Status breakdown
- Allocation button
"""

from typing import List, Dict, Any

import pandas as pd
import streamlit as st

from database import db_manager
from engine.allocation_engine import allocate_portfolio


def _load_cases() -> List[Dict[str, Any]]:
    return db_manager.get_all_cases()


def _load_dcas() -> List[Dict[str, Any]]:
    return db_manager.get_all_dcas()


def render():
    st.subheader("📊 Portfolio Overview")
    
    # Load data
    cases = _load_cases()
    dcas = _load_dcas()
    
    if not cases:
        st.error("❌ No cases found in database.")
        st.markdown(
            """
            **Database appears empty.**  
            
            To reload demo data:
            1. Stop the app (Ctrl+C)
            2. Delete `fedex_dca.db` file
            3. Run `streamlit run app.py` again
            
            The app will auto-load 50 demo cases on startup.
            """
        )
        return
    
    if not dcas:
        st.error("❌ No DCAs found in database.")
        st.markdown(
            """
            **DCA data missing.**  
            
            To reload demo data:
            1. Stop the app (Ctrl+C)
            2. Delete `fedex_dca.db` file
            3. Run `streamlit run app.py` again
            """
        )
        return
    
    df = pd.DataFrame(cases)
    
    # Summary metrics
    st.markdown("### 📈 Portfolio Metrics")
    
    col1, col2, col3, col4 = st.columns(4)
    
    total_cases = len(df)
    total_outstanding = df["amount_due"].sum()
    avg_days_overdue = df["days_overdue"].mean()
    unassigned_cases = len(df[df["assigned_dca_id"].isna()])
    
    col1.metric("Total Cases", total_cases)
    col2.metric("Total Outstanding", f"${total_outstanding:,.0f}")
    col3.metric("Avg Days Overdue", f"{avg_days_overdue:.0f}")
    col4.metric("Unassigned Cases", unassigned_cases)
    
    st.markdown("---")
    
    # Risk distribution
    st.markdown("### 🎯 Risk Distribution")
    
    risk_counts = df["risk_level"].value_counts()
    risk_amounts = df.groupby("risk_level")["amount_due"].sum()
    
    risk_col1, risk_col2 = st.columns(2)
    
    with risk_col1:
        st.markdown("#### By Case Count")
        risk_df = pd.DataFrame({
            "Risk Level": risk_counts.index,
            "Count": risk_counts.values,
        })
        st.dataframe(risk_df, use_container_width=True, hide_index=True)
    
    with risk_col2:
        st.markdown("#### By Amount")
        risk_amount_df = pd.DataFrame({
            "Risk Level": risk_amounts.index,
            "Total Amount": risk_amounts.values,
        })
        risk_amount_df["Total Amount"] = risk_amount_df["Total Amount"].apply(
            lambda x: f"${x:,.0f}"
        )
        st.dataframe(risk_amount_df, use_container_width=True, hide_index=True)
    
    # Risk distribution chart
    st.markdown("#### Risk Level Distribution (by Amount)")
    risk_chart_data = df.groupby("risk_level")["amount_due"].sum().reset_index()
    risk_chart_data.columns = ["Risk Level", "Amount"]
    st.bar_chart(risk_chart_data.set_index("Risk Level"))
    
    st.markdown("---")
    
    # Status breakdown
    st.markdown("### 📋 Status Breakdown")
    
    status_counts = df["status"].value_counts()
    status_amounts = df.groupby("status")["amount_due"].sum()
    
    status_col1, status_col2 = st.columns(2)
    
    with status_col1:
        st.markdown("#### By Case Count")
        status_df = pd.DataFrame({
            "Status": status_counts.index,
            "Count": status_counts.values,
        })
        st.dataframe(status_df, use_container_width=True, hide_index=True)
    
    with status_col2:
        st.markdown("#### By Amount")
        status_amount_df = pd.DataFrame({
            "Status": status_amounts.index,
            "Total Amount": status_amounts.values,
        })
        status_amount_df["Total Amount"] = status_amount_df["Total Amount"].apply(
            lambda x: f"${x:,.0f}"
        )
        st.dataframe(status_amount_df, use_container_width=True, hide_index=True)
    
    st.markdown("---")
    
    # Geography and Industry breakdown
    st.markdown("### 🌍 Portfolio Composition")
    
    comp_col1, comp_col2 = st.columns(2)
    
    with comp_col1:
        st.markdown("#### By Geography")
        geo_counts = df["geography"].value_counts()
        geo_df = pd.DataFrame({
            "Geography": geo_counts.index,
            "Cases": geo_counts.values,
        })
        st.dataframe(geo_df, use_container_width=True, hide_index=True)
    
    with comp_col2:
        st.markdown("#### By Industry")
        industry_counts = df["industry"].value_counts()
        industry_df = pd.DataFrame({
            "Industry": industry_counts.index,
            "Cases": industry_counts.values,
        })
        st.dataframe(industry_df, use_container_width=True, hide_index=True)
    
    st.markdown("---")
    
    # Allocation section
    st.markdown("### 🚀 Allocation Engine")
    
    if unassigned_cases > 0:
        st.info(
            f"You have **{unassigned_cases} unassigned cases**. "
            f"Click the button below to run the intelligent allocation engine."
        )
        
        if st.button("🚀 Allocate Portfolio", type="primary", use_container_width=True):
            with st.spinner("Running allocation engine..."):
                results = allocate_portfolio()
                
                if results:
                    st.success(
                        f"✅ **Allocation Complete!**\n\n"
                        f"- Assigned **{results['assigned_count']}** cases\n"
                        f"- Across **{results['dca_count']}** DCAs\n"
                        f"- Average match score: **{results['avg_score']:.1%}**"
                    )
                    
                    # Show allocation summary
                    st.markdown("#### Allocation Summary")
                    allocation_df = pd.DataFrame(results["allocations"])
                    st.dataframe(
                        allocation_df[["case_id", "customer_name", "assigned_dca_name", "match_score"]],
                        use_container_width=True,
                        hide_index=True,
                    )
                    
                    st.info(
                        "💡 Go to **Allocation Detail View** to see full explainability "
                        "for any case, including match factors and alternative DCAs."
                    )
                    
                    st.rerun()
                else:
                    st.error("Allocation failed. Please check the logs.")
    else:
        st.success("✅ All cases are already assigned to DCAs.")
        
        if st.button("🔄 Re-allocate All Cases", help="Clear assignments and re-run allocation"):
            with st.spinner("Clearing assignments..."):
                # Clear all assignments
                for case in cases:
                    db_manager.assign_case_to_dca(case["case_id"], None)
                
                # Reset DCA loads
                for dca in dcas:
                    db_manager.update_dca_load(dca["dca_id"], 0)
                
                st.success("Assignments cleared. Click 'Allocate Portfolio' to reassign.")
                st.rerun()
    
    st.markdown("---")
    
    # DCA capacity overview
    st.markdown("### 👥 DCA Capacity Overview")
    
    dca_df = pd.DataFrame(dcas)
    
    if not dca_df.empty:
        dca_display = dca_df[["name", "current_load", "max_capacity", "base_success_rate"]].copy()
        dca_display["utilization"] = (
            dca_display["current_load"] / dca_display["max_capacity"] * 100
        ).round(1).astype(str) + "%"
        dca_display["base_success_rate"] = (dca_display["base_success_rate"] * 100).round(1).astype(str) + "%"
        dca_display.columns = ["DCA Name", "Current Load", "Max Capacity", "Success Rate", "Utilization"]
        
        st.dataframe(dca_display, use_container_width=True, hide_index=True)
    else:
        st.info("No DCAs configured yet.")
    
    st.markdown("---")
    
    # Quick stats
    with st.expander("📊 Additional Portfolio Insights"):
        st.markdown("#### Segment Distribution")
        segment_counts = df["segment"].value_counts()
        segment_df = pd.DataFrame({
            "Segment": segment_counts.index,
            "Cases": segment_counts.values,
            "Total Amount": df.groupby("segment")["amount_due"].sum().values,
        })
        segment_df["Total Amount"] = segment_df["Total Amount"].apply(lambda x: f"${x:,.0f}")
        st.table(segment_df)
        
        st.markdown("#### Aging Analysis")
        df["aging_bucket"] = pd.cut(
            df["days_overdue"],
            bins=[0, 30, 60, 90, float("inf")],
            labels=["0-30 days", "31-60 days", "61-90 days", "90+ days"],
        )
        aging_counts = df["aging_bucket"].value_counts().sort_index()
        aging_df = pd.DataFrame({
            "Aging Bucket": aging_counts.index,
            "Cases": aging_counts.values,
            "Total Amount": df.groupby("aging_bucket")["amount_due"].sum().sort_index().values,
        })
        aging_df["Total Amount"] = aging_df["Total Amount"].apply(lambda x: f"${x:,.0f}")
        st.table(aging_df)
