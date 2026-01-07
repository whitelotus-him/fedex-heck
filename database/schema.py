"""
FedEx DCA Platform - Database Schema

Defines the SQLite schema for:
- Cases
- DCAs
- Activity Log
"""

import sqlite3
import os
from config import DATABASE_PATH


def get_schema_connection(path: str = None) -> sqlite3.Connection:
    """Get a connection to the database, creating the directory if needed."""
    if path is None:
        path = DATABASE_PATH
    
    # Only create directory if path contains a directory component
    dir_path = os.path.dirname(path)
    if dir_path:  # Only if there's actually a directory in the path
        os.makedirs(dir_path, exist_ok=True)
    
    return sqlite3.connect(path)


def initialize_database(db_path: str = None):
    """Initialize the database schema (idempotent - safe to run multiple times)."""
    if db_path is None:
        db_path = DATABASE_PATH
    
    conn = get_schema_connection(db_path)
    cursor = conn.cursor()

    # Create DCAs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dcas (
            dca_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            specialization_industry TEXT,
            specialization_geography TEXT,
            specialization_segment TEXT,
            max_capacity INTEGER DEFAULT 10,
            current_load INTEGER DEFAULT 0,
            base_success_rate REAL DEFAULT 0.7,
            avg_days_to_recovery INTEGER DEFAULT 45,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create Cases table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cases (
            case_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            invoice_number TEXT UNIQUE,
            amount_due REAL NOT NULL,
            days_overdue INTEGER DEFAULT 0,
            industry TEXT,
            geography TEXT,
            segment TEXT,
            risk_score REAL,
            risk_level TEXT,
            status TEXT DEFAULT 'NEW',
            assigned_dca_id INTEGER,
            avg_days_to_pay INTEGER,
            past_delinquencies INTEGER DEFAULT 0,
            broken_ptp_count INTEGER DEFAULT 0,
            contact_response_rate REAL DEFAULT 0.5,
            default_probability REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (assigned_dca_id) REFERENCES dcas(dca_id)
        )
    """)

    # Create Activity Log table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_log (
            activity_id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER NOT NULL,
            user_role TEXT,
            user_name TEXT,
            action_type TEXT NOT NULL,
            old_status TEXT,
            new_status TEXT,
            contact_method TEXT,
            contact_outcome TEXT,
            notes TEXT,
            ptp_date DATE,
            ptp_amount REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (case_id) REFERENCES cases(case_id)
        )
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    initialize_database()
    print("Database schema initialized successfully!")
