"""
FedEx DCA Platform - Chart Helpers

Reusable plotting utilities for Streamlit dashboards.
"""

from typing import Optional

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from config import RISK_COLORS


def plot_risk_distribution(df: pd.DataFrame):
    """Pie chart of cases by risk_level."""
    if df.empty or "risk_level" not in df.columns:
        return None

    risk_counts = df["risk_level"].value_counts()
    labels = risk_counts.index.tolist()
    sizes = risk_counts.values.tolist()
    colors = [RISK_COLORS.get(r, "#999999") for r in labels]

    fig, ax = plt.subplots()
    ax.pie(sizes, labels=labels, autopct="%1.1f%%", colors=colors, startangle=140)
    ax.set_title("Portfolio Risk Distribution")
    return fig


def plot_cases_by_status(df: pd.DataFrame):
    """Bar chart of cases by status."""
    if df.empty or "status" not in df.columns:
        return None

    status_counts = df["status"].value_counts().reset_index()
    status_counts.columns = ["status", "count"]

    fig, ax = plt.subplots()
    sns.barplot(data=status_counts, x="status", y="count", ax=ax, palette="Blues_d")
    ax.set_title("Cases by Status")
    ax.set_xlabel("Status")
    ax.set_ylabel("Number of Cases")
    plt.xticks(rotation=45, ha="right")
    fig.tight_layout()
    return fig


def plot_cases_by_dca(df: pd.DataFrame):
    """Bar chart of cases per DCA."""
    if df.empty or "assigned_dca_id" not in df.columns:
        return None

    counts = df["assigned_dca_id"].fillna(0).value_counts().reset_index()
    counts.columns = ["dca_id", "count"]

    fig, ax = plt.subplots()
    sns.barplot(data=counts, x="dca_id", y="count", ax=ax, palette="Purples_d")
    ax.set_title("Cases by DCA (0 = Unassigned)")
    ax.set_xlabel("DCA ID")
    ax.set_ylabel("Number of Cases")
    fig.tight_layout()
    return fig
