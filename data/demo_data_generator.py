"""
FedEx DCA Platform - Demo Data Generator

Generates realistic demo data that showcases all platform features.
"""

import random
import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Any


# Seed for reproducibility
random.seed(42)


# Reference data
INDUSTRIES = ["Manufacturing", "Retail", "Technology", "Healthcare", "Transportation"]
GEOGRAPHIES = ["North America", "Europe", "Asia Pacific", "Latin America"]
SEGMENTS = ["MICRO", "SMALL", "MEDIUM", "LARGE"]
RISK_LEVELS = ["Low", "Medium", "High", "Critical"]
STATUSES = ["NEW", "ASSIGNED", "IN_PROGRESS", "PROMISE_TO_PAY", "ESCALATED", "RESOLVED"]


def ensure_schema_exists(conn: sqlite3.Connection):
    """Ensure all required tables exist."""
    cursor = conn.cursor()
    
    # Create dcas table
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
    
    # Create cases table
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
    
    # Create activity_log table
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


def generate_dcas() -> List[Dict[str, Any]]:
    """Generate 8 diverse DCAs with specializations."""
    dcas = [
        {
            "name": "DCA-Alpha Collections",
            "specialization_industry": "Manufacturing",
            "specialization_geography": "North America",
            "specialization_segment": "LARGE",
            "max_capacity": 15,
            "current_load": 0,
            "base_success_rate": 0.78,
            "avg_days_to_recovery": 42,
        },
        {
            "name": "DCA-Beta Recovery",
            "specialization_industry": "Retail",
            "specialization_geography": "North America",
            "specialization_segment": "MEDIUM",
            "max_capacity": 20,
            "current_load": 0,
            "base_success_rate": 0.72,
            "avg_days_to_recovery": 35,
        },
        {
            "name": "DCA-Gamma Partners",
            "specialization_industry": "Technology",
            "specialization_geography": "Europe",
            "specialization_segment": "SMALL",
            "max_capacity": 25,
            "current_load": 0,
            "base_success_rate": 0.68,
            "avg_days_to_recovery": 28,
        },
        {
            "name": "DCA-Delta Solutions",
            "specialization_industry": "Healthcare",
            "specialization_geography": "North America",
            "specialization_segment": "MEDIUM",
            "max_capacity": 18,
            "current_load": 0,
            "base_success_rate": 0.75,
            "avg_days_to_recovery": 38,
        },
        {
            "name": "DCA-Epsilon Global",
            "specialization_industry": "Manufacturing",
            "specialization_geography": "Asia Pacific",
            "specialization_segment": "LARGE",
            "max_capacity": 12,
            "current_load": 0,
            "base_success_rate": 0.70,
            "avg_days_to_recovery": 45,
        },
        {
            "name": "DCA-Zeta Services",
            "specialization_industry": "Retail",
            "specialization_geography": "Europe",
            "specialization_segment": "SMALL",
            "max_capacity": 22,
            "current_load": 0,
            "base_success_rate": 0.65,
            "avg_days_to_recovery": 32,
        },
        {
            "name": "DCA-Theta Associates",
            "specialization_industry": "Technology",
            "specialization_geography": "North America",
            "specialization_segment": "MEDIUM",
            "max_capacity": 16,
            "current_load": 0,
            "base_success_rate": 0.71,
            "avg_days_to_recovery": 36,
        },
        {
            "name": "DCA-Omega Recovery",
            "specialization_industry": "Transportation",
            "specialization_geography": "Latin America",
            "specialization_segment": "SMALL",
            "max_capacity": 20,
            "current_load": 0,
            "base_success_rate": 0.62,
            "avg_days_to_recovery": 40,
        },
    ]
    return dcas


def generate_cases(num_cases: int = 50) -> List[Dict[str, Any]]:
    """Generate diverse cases covering all scenarios."""
    
    customer_names = [
        "Acme Corp", "Global Industries", "TechStart Inc", "MediCare Systems",
        "RetailPro LLC", "ManufacturePlus", "DataDrive Solutions", "HealthFirst Group",
        "AutoParts Unlimited", "FoodService Partners", "LogisticsPro Inc",
        "BuildMaster Construction", "EnergySource Systems", "PharmaCo International",
        "TransportHub LLC", "CloudTech Ventures", "BioMed Solutions",
        "ElectronicsPro", "ChemicalWorks Inc", "PackagingPlus Co",
        "FastShip Logistics", "IndustrialTools Ltd", "ConsumerGoods Corp",
        "AgriTech Innovations", "FinanceServices Inc", "TelecomLink Group",
        "MarketingHub LLC", "ConsultingPro Partners", "LegalServices Inc",
        "AccountingSolutions", "HRManagement Corp", "TrainingCenter Ltd",
        "PropertyManagement Inc", "InsurancePlus LLC", "InvestmentGroup Partners",
        "BankingServices Corp", "CreditSolutions Inc", "LeasingPro LLC",
        "RealEstate Ventures", "ConstructionPro Inc", "DesignStudio LLC",
        "ArchitectsGroup", "EngineeringWorks Inc", "SoftwareDev Partners",
        "AppSolutions LLC", "GameDev Studios", "MediaProduction Inc",
        "PublishingHouse LLC", "PrintingServices Corp", "AdvertisingPro Inc",
    ]
    
    cases = []
    
    for i in range(num_cases):
        industry = random.choice(INDUSTRIES)
        geography = random.choice(GEOGRAPHIES)
        segment = random.choices(SEGMENTS, weights=[0.25, 0.35, 0.25, 0.15])[0]
        
        if segment == "MICRO":
            amount_due = random.randint(5000, 25000)
        elif segment == "SMALL":
            amount_due = random.randint(25000, 75000)
        elif segment == "MEDIUM":
            amount_due = random.randint(75000, 200000)
        else:
            amount_due = random.randint(200000, 500000)
        
        days_overdue = random.choices(
            [random.randint(5, 30), random.randint(31, 60), random.randint(61, 90), random.randint(91, 180)],
            weights=[0.4, 0.3, 0.2, 0.1],
        )[0]
        
        if days_overdue > 90:
            risk_level = random.choices(["High", "Critical"], weights=[0.4, 0.6])[0]
        elif days_overdue > 60:
            risk_level = random.choices(["Medium", "High"], weights=[0.5, 0.5])[0]
        elif days_overdue > 30:
            risk_level = random.choices(["Low", "Medium"], weights=[0.4, 0.6])[0]
        else:
            risk_level = random.choices(["Low", "Medium"], weights=[0.7, 0.3])[0]
        
        risk_score = {
            "Low": random.uniform(20, 40),
            "Medium": random.uniform(40, 65),
            "High": random.uniform(65, 85),
            "Critical": random.uniform(85, 98),
        }[risk_level]
        
        status = random.choices(STATUSES, weights=[0.25, 0.20, 0.30, 0.10, 0.10, 0.05])[0]
        
        case = {
            "customer_name": customer_names[i],
            "invoice_number": f"INV-2024-{10000 + i}",
            "amount_due": amount_due,
            "days_overdue": days_overdue,
            "industry": industry,
            "geography": geography,
            "segment": segment,
            "risk_score": risk_score,
            "risk_level": risk_level,
            "status": status,
            "assigned_dca_id": None,
            "avg_days_to_pay": random.randint(30, 90),
            "past_delinquencies": random.choices([0, 1, 2, 3, 4], weights=[0.3, 0.3, 0.2, 0.1, 0.1])[0],
            "broken_ptp_count": random.choices([0, 1, 2, 3], weights=[0.5, 0.3, 0.15, 0.05])[0],
            "contact_response_rate": random.uniform(0.3, 0.9),
            "default_probability": 1 - (risk_score / 100),
            "created_at": (datetime.now() - timedelta(days=days_overdue)).isoformat(),
        }
        
        cases.append(case)
    
    return cases


def insert_demo_data(db_path: str = "fedex_dca.db"):
    """Insert demo data into database."""
    
    conn = sqlite3.connect(db_path)
    
    # Ensure schema exists first
    print("Ensuring database schema exists...")
    ensure_schema_exists(conn)
    
    cursor = conn.cursor()
    
    # Clear existing data
    print("Clearing existing data...")
    cursor.execute("DELETE FROM activity_log")
    cursor.execute("DELETE FROM cases")
    cursor.execute("DELETE FROM dcas")
    conn.commit()
    
    # Insert DCAs
    print("Inserting DCAs...")
    dcas = generate_dcas()
    for dca in dcas:
        cursor.execute(
            """
            INSERT INTO dcas (
                name, specialization_industry, specialization_geography,
                specialization_segment, max_capacity, current_load,
                base_success_rate, avg_days_to_recovery
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                dca["name"], dca["specialization_industry"], dca["specialization_geography"],
                dca["specialization_segment"], dca["max_capacity"], dca["current_load"],
                dca["base_success_rate"], dca["avg_days_to_recovery"],
            ),
        )
    conn.commit()
    print(f"✅ Inserted {len(dcas)} DCAs")
    
    # Insert Cases
    print("Inserting cases...")
    cases = generate_cases(50)
    for case in cases:
        cursor.execute(
            """
            INSERT INTO cases (
                customer_name, invoice_number, amount_due, days_overdue,
                industry, geography, segment, risk_score, risk_level,
                status, assigned_dca_id, avg_days_to_pay, past_delinquencies,
                broken_ptp_count, contact_response_rate, default_probability,
                created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                case["customer_name"], case["invoice_number"], case["amount_due"], case["days_overdue"],
                case["industry"], case["geography"], case["segment"], case["risk_score"], case["risk_level"],
                case["status"], case["assigned_dca_id"], case["avg_days_to_pay"], case["past_delinquencies"],
                case["broken_ptp_count"], case["contact_response_rate"], case["default_probability"],
                case["created_at"],
            ),
        )
    conn.commit()
    print(f"✅ Inserted {len(cases)} cases")
    
    conn.close()
    print("\n🎉 Demo data generation complete!")


if __name__ == "__main__":
    insert_demo_data()
