"""
FedEx DCA Platform - Streamlit App (Day 1 Smoke Test)

This minimal app:
- Sets up basic page config
- Shows a sidebar menu
- Displays a simple table of cases and DCAs from SQLite
"""

import streamlit as st
import pandas as pd

from config import PAGE_TITLE, PAGE_ICON, LAYOUT
from database.schema import initialize_database
from database import db_manager


# -----------------------------------------------------------------------------
# INITIALIZATION
# -----------------------------------------------------------------------------
def init_app():
    """Initialize database schema (idempotent)."""
    initialize_database()


# -----------------------------------------------------------------------------
# DATA LOADERS
# -----------------------------------------------------------------------------
def load_cases():
    cases = db_manager.get_all_cases()
    if not cases:
        return pd.DataFrame()
    return pd.DataFrame(cases)


def load_dcas():
    dcas = db_manager.get_all_dcas()
    if not dcas:
        return pd.DataFrame()
    return pd.DataFrame(dcas)


# -----------------------------------------------------------------------------
# MAIN UI
# -----------------------------------------------------------------------------
def main():
    # Page configuration
    st.set_page_config(page_title=PAGE_TITLE, page_icon=PAGE_ICON, layout=LAYOUT)

    st.title("📦 FedEx Collections Prototype (Day 1)")
    st.markdown(
        "This is a minimal smoke test: **Streamlit + SQLite + Mock Data** are connected."
    )

    # Sidebar navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.radio("Go to", ["Portfolio Cases", "DCA Profiles", "About"])

    if page == "Portfolio Cases":
        st.subheader("Current Portfolio Cases")

        cases_df = load_cases()
        if cases_df.empty:
            st.warning("No cases found in the database. Did you run the mock data generator?")
            st.code("python -m utils.mock_data_generator")
        else:
            st.write(f"Total cases: **{len(cases_df)}**")
            st.dataframe(
                cases_df[
                    [
                        "case_id",
                        "customer_id",
                        "customer_name",
                        "amount_due",
                        "due_date",
                        "days_overdue",
                        "risk_level",
                        "risk_score",
                        "status",
                        "assigned_dca_id",
                    ]
                ],
                use_container_width=True,
            )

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
            **FedEx DCA Collections Platform - Week 1 Prototype**

            - Backend: SQLite database with cases, DCAs, and historical data  
            - Frontend: Streamlit multi-page interface (to be expanded)  
            - Today: We verified that the data layer and app shell work.  

            Next steps:
            1. Implement the intelligent allocation engine  
            2. Add dashboards (portfolio overview, DCA scoreboard, priority list)  
            3. Build case workflow + SLA tracking views  
            """
        )


if __name__ == "__main__":
    init_app()
    main()
