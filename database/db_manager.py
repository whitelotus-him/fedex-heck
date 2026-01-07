"""
FedEx DCA Platform - Database Manager

Provides:
- get_connection(): context-managed SQLite connection
- Basic CRUD helpers for common entities (cases, dcas, historical_cases)
"""

import sqlite3
from contextlib import contextmanager
from typing import List, Dict, Any, Optional

from config import DATABASE_PATH


@contextmanager
def get_connection(db_path: Optional[str] = None):
    """Context manager that yields a SQLite connection and closes it."""
    path = db_path or DATABASE_PATH
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


# -------------------------------------------------------------------------
# CASE QUERIES
# -------------------------------------------------------------------------
def insert_case(case_data: Dict[str, Any]) -> int:
    """Insert a single case and return its new case_id."""
    columns = ", ".join(case_data.keys())
    placeholders = ", ".join(["?"] * len(case_data))
    values = list(case_data.values())

    query = f"INSERT INTO cases ({columns}) VALUES ({placeholders});"

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, values)
        return cur.lastrowid


def get_all_cases() -> List[Dict[str, Any]]:
    """Return all cases as list of dicts."""
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM cases;")
        rows = cur.fetchall()
        return [dict(row) for row in rows]


def get_unassigned_cases() -> List[Dict[str, Any]]:
    """Return cases that do not yet have an assigned DCA."""
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM cases WHERE assigned_dca_id IS NULL;")
        rows = cur.fetchall()
        return [dict(row) for row in rows]


def update_case_status(case_id: int, new_status: str) -> None:
    """Update status and updated_at for a case."""
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE cases
            SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE case_id = ?;
            """,
            (new_status, case_id),
        )


def assign_case_to_dca(case_id: int, dca_id: int) -> None:
    """Assign a case to a DCA and update timestamps."""
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE cases
            SET assigned_dca_id = ?, updated_at = CURRENT_TIMESTAMP
            WHERE case_id = ?;
            """,
            (dca_id, case_id),
        )


# -------------------------------------------------------------------------
# DCA QUERIES
# -------------------------------------------------------------------------
def insert_dca(dca_data: Dict[str, Any]) -> int:
    """Insert a DCA profile."""
    columns = ", ".join(dca_data.keys())
    placeholders = ", ".join(["?"] * len(dca_data))
    values = list(dca_data.values())

    query = f"INSERT INTO dcas ({columns}) VALUES ({placeholders});"

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, values)
        return cur.lastrowid


def get_all_dcas() -> List[Dict[str, Any]]:
    """Return all DCA profiles."""
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM dcas;")
        rows = cur.fetchall()
        return [dict(row) for row in rows]


def update_dca_load(dca_id: int, new_load: int) -> None:
    """Update current workload for a DCA."""
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE dcas
            SET current_load = ?, updated_at = CURRENT_TIMESTAMP
            WHERE dca_id = ?;
            """,
            (new_load, dca_id),
        )


# -------------------------------------------------------------------------
# HISTORICAL CASES
# -------------------------------------------------------------------------
def insert_historical_case(hist_data: Dict[str, Any]) -> int:
    """Insert a single historical case."""
    columns = ", ".join(hist_data.keys())
    placeholders = ", ".join(["?"] * len(hist_data))
    values = list(hist_data.values())

    query = f"INSERT INTO historical_cases ({columns}) VALUES ({placeholders});"

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, values)
        return cur.lastrowid


def get_recent_historical_cases(limit: int = 50) -> List[Dict[str, Any]]:
    """Get the most recent historical cases."""
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT * FROM historical_cases
            ORDER BY historical_id DESC
            LIMIT ?;
            """,
            (limit,),
        )
        rows = cur.fetchall()
        return [dict(row) for row in rows]


# -------------------------------------------------------------------------
# ACTIVITY LOG
# -------------------------------------------------------------------------
def log_activity(activity_data: Dict[str, Any]) -> int:
    """Insert an activity log row."""
    columns = ", ".join(activity_data.keys())
    placeholders = ", ".join(["?"] * len(activity_data))
    values = list(activity_data.values())

    query = f"INSERT INTO activity_log ({columns}) VALUES ({placeholders});"

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, values)
        return cur.lastrowid


def get_activity_for_case(case_id: int) -> List[Dict[str, Any]]:
    """Get chronological activity history for a case."""
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT * FROM activity_log
            WHERE case_id = ?
            ORDER BY created_at ASC;
            """,
            (case_id,),
        )
        rows = cur.fetchall()
        return [dict(row) for row in rows]
