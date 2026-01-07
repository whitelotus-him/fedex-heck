"""
FedEx DCA Platform - Streamlit App (Complete with Auto-Demo-Load)

Provides all core features with automatic demo data loading on first run.
"""

import os
import streamlit as st
import pandas as pd

from config import PAGE_TITLE, PAGE_ICON, LAYOUT, DATABASE_PATH
from database.schema import initialize_database
from database import db_manager
from models.ml_predictor import add_default_probability
from auth import initialize_session_state, show_login
from views import (
    portfolio_dashboard,
    priority_list,
    case_list,
    case_detail,
    dca_scoreboard,
    dca_queue,
    allocation_detail,
    audit_trail,
    cash_flow_forecast,
)

# ===== PAGE CONFIG (Must be first Streamlit command) =====
st.set_page_config(
    page_title=PAGE_TITLE,
    page_icon=PAGE_ICON,
    layout=LAYOUT
)

# ===== FORCE LOGOUT BUTTON =====

# ===== AUTHENTICATION CHECK =====
initialize_session_state()

if not st.session_state.authenticated:
    show_login()
    st.stop()  # CRITICAL - stops here if not authenticated

# ===== USER IS AUTHENTICATED - Show user info in sidebar =====
st.sidebar.success(f"👤 {st.session_state.user_name}")
st.sidebar.info(f"🎭 Role: {st.session_state.user_role}")

if st.sidebar.button("Logout"):
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()

# -----------------------------------------------------------------------------
# INITIALIZATION
# -----------------------------------------------------------------------------
def init_app():
    """Initialize database schema and load demo data if needed."""
    
    # Always initialize schema (idempotent - creates tables if not exist)
    initialize_database()
    
    # Check if we need to load demo data
    cases = db_manager.get_all_cases()
    dcas = db_manager.get_all_dcas()
    
    # Auto-load demo data if database is empty
    if not cases or not dcas:
        print("=" * 60)
        print("📦 First run detected - Loading demo data...")
        print("=" * 60)
        from data.demo_data_generator import insert_demo_data
        insert_demo_data()
        print("=" * 60)
        print("✅ Demo data loaded! App ready.")
        print("=" * 60)


# -----------------------------------------------------------------------------
# DATA LOADERS
# -----------------------------------------------------------------------------
def load_cases():
    cases = db_manager.get_all_cases()
    if not cases:
        return pd.DataFrame()
    df = pd.DataFrame(cases)
    if "default_probability" not in df.columns:
        df = add_default_probability(df)
    return df


def load_dcas():
    dcas = db_manager.get_all_dcas()
    if not dcas:
        return pd.DataFrame()
    return pd.DataFrame(dcas)


# -----------------------------------------------------------------------------
# MAIN UI
# -----------------------------------------------------------------------------
def main():
    
    st.title("📦 FedEx Collections Prototype")
    st.markdown(
        "Complete operational platform: Allocation, Workflow, Analytics, Compliance & Forecasting."
    )

    st.sidebar.title("Navigation")
    
    # Role-based navigation menu
    if st.session_state.user_role == "DCA":
        available_pages = [
            "DCA Queue (My Queue)",
            "Case Management",
            "About",
        ]
    elif st.session_state.user_role == "Analyst":
        available_pages = [
            "Portfolio Dashboard",
            "Priority List",
            "Case Management",
            "DCA Scoreboard",
            "Allocation Detail View",
            "Audit Trail",
            "Cash Flow Forecast",
            "DCA Profiles",
            "About",
        ]
    else:  # Admin - Full Access
        available_pages = [
            "Portfolio Dashboard",
            "Priority List",
            "Case Management",
            "DCA Scoreboard",
            "DCA Queue (My Queue)",
            "Allocation Detail View",
            "Audit Trail",
            "Cash Flow Forecast",
            "DCA Profiles",
            "About",
        ]
    
    page = st.sidebar.radio("Go to", available_pages)


    if page == "Portfolio Dashboard":
        portfolio_dashboard.render()

    elif page == "Priority List":
        priority_list.render()

    elif page == "Case Management":
        col_left, col_right = st.columns([2, 3])

        with col_left:
            selected_case_id = case_list.render()

        with col_right:
            case_detail.render(selected_case_id)

    elif page == "DCA Scoreboard":
        dca_scoreboard.render()

    elif page == "DCA Queue (My Queue)":
        dca_queue.render()

    elif page == "Allocation Detail View":
        allocation_detail.render()

    elif page == "Audit Trail":
        audit_trail.render()

    elif page == "Cash Flow Forecast":
        cash_flow_forecast.render()

    elif page == "DCA Profiles":
        st.subheader("DCA Profiles")

        dcas_df = load_dcas()
        if dcas_df.empty:
            st.warning("No DCA profiles found in the database.")
        else:
            st.write(f"Total DCAs: **{len(dcas_df)}**")
            st.dataframe(
                dcas_df[
                    [
                        "dca_id",
                        "name",
                        "specialization_industry",
                        "specialization_geography",
                        "specialization_segment",
                        "max_capacity",
                        "current_load",
                        "base_success_rate",
                        "avg_days_to_recovery",
                    ]
                ],
                use_container_width=True,
            )

    else:
        st.subheader("About This Prototype")
        st.markdown(
            """
            **FedEx DCA Collections Platform - Complete Prototype** ✅
            
            ### Implemented Features:
            
            ✅ **Intelligent Allocation Engine**
            - Multi-factor matching (industry, geography, segment, workload)
            - Full explainability with alternative rankings
            - Manual override capability
            
            ✅ **Case Management Workflow**
            - Complete lifecycle from NEW → RESOLVED
            - State machine with validation
            - SLA tracking and breach detection
            
            ✅ **DCA Performance Scoreboard**
            - Success rates by segment
            - SLA compliance tracking
            - Workload distribution
            
            ✅ **DCA Queue (Agent View)**
            - Prioritized work queue
            - Quick action buttons
            - SLA countdown timers
            
            ✅ **Collections Playbook**
            - 5 pre-configured strategies
            - Auto-assignment based on case attributes
            - Step-by-step guidance
            
            ✅ **Complete Audit Trail**
            - Immutable activity log
            - Filters and search
            - CSV export
            - Case-specific timeline
            
            ✅ **Cash Flow Forecast**
            - 90-day recovery prediction
            - Interactive What-If analysis
            - FedEx management insights
            - Scenario analysis
            
            ### What's Next (Production Phase):
            
            - Real-time ERP/AR integration
            - ML model training on historical data
            - RPA automation for legacy systems
            - Mobile app for DCA agents
            - Advanced analytics and reporting
            - Enterprise security and compliance
            
            ---
            
            **Built for FedEx SMART Hackathon**  
            *Demonstrating operational excellence through intelligent automation*
            """
        )


if __name__ == "__main__":
    init_app()
    main()
