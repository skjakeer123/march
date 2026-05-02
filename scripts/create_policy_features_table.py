#!/usr/bin/env python3
"""
Create policy_features table to store extracted Must Have, Good to Have, and Add-on features
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'policies.db')

def create_policy_features_table():
    """Create the policy_features table"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Create policy_features table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS policy_features (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            policy_id TEXT NOT NULL UNIQUE,

            -- Must Have Features
            claim_settlement_ratio TEXT,
            hospital_network TEXT,
            room_rent TEXT,
            copayment TEXT,
            restoration_benefit TEXT,
            pre_post_hospitalization_coverage TEXT,

            -- Good to Have Features
            waiting_period TEXT,
            no_claim_bonus TEXT,
            disease_sub_limits TEXT,
            alternate_treatment_coverage TEXT,
            maternity_care TEXT,
            newborn_care TEXT,
            health_checkups TEXT,

            -- Add-ons
            domiciliary TEXT,
            outpatient_department TEXT,
            lifelong_renewal TEXT,
            critical_illness_rider TEXT,
            accident_disability_rider TEXT,

            -- Metadata
            extraction_source TEXT, -- 'document' or 'web_scraping'
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            confidence_score REAL, -- 0.0 to 1.0, how confident we are in extracted data

            FOREIGN KEY (policy_id) REFERENCES policies(id)
        )
    ''')

    # Create indexes for better query performance
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_features_policy_id ON policy_features(policy_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_features_extraction_source ON policy_features(extraction_source)')

    conn.commit()
    print("✓ Created policy_features table successfully")

    # Show table schema
    cursor.execute("PRAGMA table_info(policy_features)")
    columns = cursor.fetchall()
    print("\nTable Schema:")
    for col in columns:
        print(f"  {col[1]}: {col[2]}")

    conn.close()

if __name__ == "__main__":
    create_policy_features_table()
