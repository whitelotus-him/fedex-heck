"""
FedEx DCA Platform - Case List View

Shows:
- Filterable/sortable table of cases
- Ability to select a case for detail view
"""

from typing import Optional

import pandas as pd
import streamlit as st

from database import db_manager
from models.ml_predictor import add_default_probability


def load_cases_df() -> pd.DataFrame:
    cases = db_manager.get_all_cases()
    if not cases:
        return pd.DataFrame()
    df = pd.DataFrame(cases)
    if "default_probability" not in df.columns:
        df = add_default_probability(df)
    return df


def render(selected_case_id: Optional[int] = None) -> Optional[int]:
    """
    Render case list and return the case_id of the selected row
    (or None if nothing selected).
    """
    st.subheader("📋 Case List")

    df = load_cases_df()
    if df.empty:
        st.warning("No cases found in the database.")
        return None

    # Filters
    col1, col2, col3 = st.columns(3)

    with col1:
        risk_options = sorted(df["risk_level"].dropna().unique().tolist())
        selected_risks = st.multiselect(
            "Risk Level",
            options=risk_options,
            default=risk_options,
        )

    with col2:
        status_options = sorted(df["status"].dropna().unique().tolist())
        selected_statuses = st.multiselect(
            "Status",
            options=status_options,
            default=status_options,
        )

    with col3:
        dca_options = sorted(df["assigned_dca_id"].fillna(0).unique().tolist())
        selected_dca = st.selectbox(
            "Assigned DCA (0 = unassigned)",
            options=dca_options,
            index=0 if dca_options else 0,
        )

    # Apply filters
    if selected_risks:
        df = df[df["risk_level"].isin(selected_risks)]

    if selected_statuses:
        df = df[df["status"].isin(selected_statuses)]

    if selected_dca is not None:
        if selected_dca == 0:
            df = df[df["assigned_dca_id"].isna()]
        else:
            df = df[df["assigned_dca_id"] == selected_dca]

    if df.empty:
        st.info("No cases match the current filters.")
        return None

    df_display = df[
        [
            "case_id",
            "customer_name",
            "amount_due",
            "days_overdue",
            "risk_level",
            "risk_score",
            "default_probability",
            "status",
            "assigned_dca_id",
        ]
    ].copy()

    df_display["amount_due"] = df_display["amount_due"].map(lambda x: f"${x:,.0f}")
    df_display["default_probability"] = (df_display["default_probability"] * 100).map(
        lambda x: f"{x:.1f}%"
    )

    st.markdown("### Cases")
    st.dataframe(df_display, use_container_width=True, height=400)

    # Choose a case via selectbox
    case_ids = df["case_id"].tolist()
    if not case_ids:
        return None

    st.markdown("### Select a Case for Details")
    selected_case_id = st.selectbox(
        "Choose case_id",
        options=case_ids,
        index=0,
        key="case_list_selected_case",
    )

    return int(selected_case_id)
