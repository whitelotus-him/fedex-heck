"""
Database Manager - All CRUD operations for cases, DCAs, and activity logs
"""

import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from config import DATABASE_PATH


def get_connection():
    """Get database connection."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # Return rows as dictionaries
    return conn


# ============================================================================
# CASES OPERATIONS
# ============================================================================

def get_all_cases() -> List[Dict]:
    """Get all cases from database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM cases ORDER BY created_at DESC")
    cases = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return cases


def get_case_by_id(case_id: int) -> Optional[Dict]:
    """Get a single case by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_cases_by_status(status: str) -> List[Dict]:
    """Get cases filtered by status."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM cases WHERE status = ? ORDER BY created_at DESC", (status,))
    cases = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return cases


def get_cases_by_dca(dca_id: int) -> List[Dict]:
    """Get all cases assigned to a specific DCA."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM cases WHERE assigned_dca_id = ? ORDER BY created_at DESC", (dca_id,))
    cases = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return cases


def update_case_status(case_id: int, new_status: str, user_name: str, user_role: str, notes: str = None):
    """Update case status and log the activity."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get old status
    cursor.execute("SELECT status FROM cases WHERE case_id = ?", (case_id,))
    row = cursor.fetchone()
    old_status = row['status'] if row else None
    
    # Update case status
    cursor.execute("UPDATE cases SET status = ? WHERE case_id = ?", (new_status, case_id))
    
    # Log activity
    cursor.execute("""
        INSERT INTO activity_log (case_id, user_role, user_name, action_type, old_status, new_status, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (case_id, user_role, user_name, 'STATUS_CHANGE', old_status, new_status, notes))
    
    conn.commit()
    conn.close()


def assign_case_to_dca(case_id: int, dca_id: int, user_name: str = "System"):
    """Assign a case to a DCA and log the activity."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get DCA name
    cursor.execute("SELECT name FROM dcas WHERE dca_id = ?", (dca_id,))
    dca_row = cursor.fetchone()
    dca_name = dca_row['name'] if dca_row else "Unknown"
    
    # Update case
    cursor.execute("""
        UPDATE cases 
        SET assigned_dca_id = ?, status = 'ASSIGNED'
        WHERE case_id = ?
    """, (dca_id, case_id))
    
    # Increment DCA load
    cursor.execute("""
        UPDATE dcas 
        SET current_load = current_load + 1
        WHERE dca_id = ?
    """, (dca_id,))
    
    # Log activity
    cursor.execute("""
        INSERT INTO activity_log (case_id, user_role, user_name, action_type, new_status, notes)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (case_id, 'System', user_name, 'ASSIGNMENT', 'ASSIGNED', f'Assigned to {dca_name}'))
    
    conn.commit()
    conn.close()


def log_activity(case_id: int, action_type: str, user_name: str, user_role: str, 
                 contact_method: str = None, contact_outcome: str = None, notes: str = None,
                 ptp_date: str = None, ptp_amount: float = None):
    """Log an activity for a case."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO activity_log 
        (case_id, user_role, user_name, action_type, contact_method, contact_outcome, notes, ptp_date, ptp_amount)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (case_id, user_role, user_name, action_type, contact_method, contact_outcome, notes, ptp_date, ptp_amount))
    
    conn.commit()
    conn.close()


# ============================================================================
# DCAs OPERATIONS
# ============================================================================

def get_all_dcas() -> List[Dict]:
    """Get all DCAs from database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM dcas ORDER BY name")
    dcas = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return dcas


def get_dca_by_id(dca_id: int) -> Optional[Dict]:
    """Get a single DCA by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM dcas WHERE dca_id = ?", (dca_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_dca_performance_metrics() -> List[Dict]:
    """Calculate real performance metrics for each DCA."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            d.dca_id,
            d.name,
            d.specialization_industry,
            d.specialization_geography,
            d.max_capacity,
            COUNT(c.case_id) as total_cases,
            SUM(CASE WHEN c.status = 'RESOLVED' THEN 1 ELSE 0 END) as resolved_cases,
            SUM(CASE WHEN c.status IN ('ASSIGNED', 'IN_PROGRESS') THEN 1 ELSE 0 END) as current_load,
            AVG(CASE WHEN c.status = 'RESOLVED' THEN c.days_overdue ELSE NULL END) as avg_days_to_resolution
        FROM dcas d
        LEFT JOIN cases c ON d.dca_id = c.assigned_dca_id
        GROUP BY d.dca_id
    """)
    
    metrics = []
    for row in cursor.fetchall():
        total = row['total_cases']
        resolved = row['resolved_cases']
        recovery_rate = (resolved / total * 100) if total > 0 else 0
        
        metrics.append({
            'dca_id': row['dca_id'],
            'name': row['name'],
            'specialization_industry': row['specialization_industry'],
            'specialization_geography': row['specialization_geography'],
            'max_capacity': row['max_capacity'],
            'current_load': row['current_load'] or 0,
            'total_cases': total,
            'resolved_cases': resolved,
            'recovery_rate': round(recovery_rate, 1),
            'avg_days_to_resolution': round(row['avg_days_to_resolution'] or 0, 1)
        })
    
    conn.close()
    return metrics


# ============================================================================
# ACTIVITY LOG OPERATIONS
# ============================================================================

def get_all_activities() -> List[Dict]:
    """Get all activity logs."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM activity_log ORDER BY created_at DESC LIMIT 500")
    activities = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return activities


def get_activities_for_case(case_id: int) -> List[Dict]:
    """Get all activities for a specific case."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM activity_log 
        WHERE case_id = ? 
        ORDER BY created_at DESC
    """, (case_id,))
    activities = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return activities


# ============================================================================
# ANALYTICS & CALCULATIONS
# ============================================================================

def get_portfolio_summary() -> Dict:
    """Get high-level portfolio statistics."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Total cases and amount
    cursor.execute("""
        SELECT 
            COUNT(*) as total_cases,
            SUM(amount_due) as total_amount,
            AVG(days_overdue) as avg_days_overdue,
            COUNT(CASE WHEN status = 'NEW' THEN 1 END) as new_cases,
            COUNT(CASE WHEN status = 'ASSIGNED' THEN 1 END) as assigned_cases,
            COUNT(CASE WHEN status = 'IN_PROGRESS' THEN 1 END) as in_progress_cases,
            COUNT(CASE WHEN status = 'RESOLVED' THEN 1 END) as resolved_cases
        FROM cases
    """)
    
    row = cursor.fetchone()
    conn.close()
    
    return {
        'total_cases': row['total_cases'] or 0,
        'total_amount': row['total_amount'] or 0,
        'avg_days_overdue': round(row['avg_days_overdue'] or 0, 1),
        'new_cases': row['new_cases'] or 0,
        'assigned_cases': row['assigned_cases'] or 0,
        'in_progress_cases': row['in_progress_cases'] or 0,
        'resolved_cases': row['resolved_cases'] or 0
    }


def calculate_risk_score(amount_due: float, days_overdue: int, past_delinquencies: int, total_portfolio: float) -> float:
    """Calculate risk score for a case."""
    amount_factor = (amount_due / total_portfolio) * 0.4 if total_portfolio > 0 else 0
    aging_factor = min(days_overdue / 90, 1.0) * 0.4
    history_factor = min(past_delinquencies / 5, 1.0) * 0.2
    
    risk_score = (amount_factor + aging_factor + history_factor) * 100
    return round(risk_score, 2)


def update_all_risk_scores():
    """Recalculate risk scores for all cases."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get total portfolio
    cursor.execute("SELECT SUM(amount_due) as total FROM cases")
    total_portfolio = cursor.fetchone()['total'] or 1
    
    # Get all cases
    cursor.execute("SELECT case_id, amount_due, days_overdue, past_delinquencies FROM cases")
    cases = cursor.fetchall()
    
    for case in cases:
        risk_score = calculate_risk_score(
            case['amount_due'],
            case['days_overdue'],
            case['past_delinquencies'] or 0,
            total_portfolio
        )
        
        # Determine risk level
        if risk_score >= 75:
            risk_level = 'CRITICAL'
        elif risk_score >= 50:
            risk_level = 'HIGH'
        elif risk_score >= 25:
            risk_level = 'MEDIUM'
        else:
            risk_level = 'LOW'
        
        # Update case
        cursor.execute("""
            UPDATE cases 
            SET risk_score = ?, risk_level = ?
            WHERE case_id = ?
        """, (risk_score, risk_level, case['case_id']))
    
    conn.commit()
    conn.close()
