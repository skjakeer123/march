#!/usr/bin/env python3
"""
Script to set specific phone numbers as premium users.
Run this on the server where the database is located.
"""

import sqlite3
from datetime import datetime, timedelta
import os

# Phone numbers to make premium (1 year subscription)
# Try multiple formats to match how they might be stored
PREMIUM_PHONES = [
    "9666217990",      # Correct number from database
    "+919666217990",
    "6301049914", 
    "+916301049914",
]

def find_database():
    """Find the correct database file."""
    possible_paths = [
        "policies.db",           # Default PolicyDatabase path
        "insurance_app.db",      # Alternative name
        "../policies.db",        # Parent directory
        "/home/gandhivijayg54/insurance-app/backend/policies.db",
        "/home/gandhivijayg54/insurance-app/policies.db",
    ]
    
    print(f"Current directory: {os.getcwd()}")
    print(f"Files in current directory: {[f for f in os.listdir('.') if f.endswith('.db')]}")
    
    for path in possible_paths:
        if os.path.exists(path):
            # Check if it has tables
            conn = sqlite3.connect(path)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [t[0] for t in cursor.fetchall()]
            conn.close()
            
            if 'users' in tables:
                print(f"Found database with users table: {path}")
                return path
            else:
                print(f"Found {path} but no users table (tables: {tables})")
    
    return None

def set_premium_users():
    db_path = find_database()
    
    if not db_path:
        print("\nERROR: Could not find database with 'users' table!")
        print("\nLet's check all .db files in the backend directory...")
        for f in os.listdir('.'):
            if f.endswith('.db'):
                conn = sqlite3.connect(f)
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [t[0] for t in cursor.fetchall()]
                conn.close()
                print(f"  {f}: tables = {tables}")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Show all users first
    print("\n--- All Users in Database ---")
    cursor.execute("SELECT id, phone_number, is_premium, premium_expiry_date FROM users")
    all_users = cursor.fetchall()
    print(f"Total users: {len(all_users)}")
    for user in all_users:
        print(f"  {user}")
    
    # Set expiry to 1 year from now
    expiry_date = (datetime.now() + timedelta(days=365)).isoformat()
    
    print("\n--- Setting Premium Status ---")
    updated_count = 0
    
    for phone in PREMIUM_PHONES:
        # Try exact match
        cursor.execute("SELECT id, phone_number, is_premium FROM users WHERE phone_number = ?", (phone,))
        user = cursor.fetchone()
        
        if user:
            user_id, phone_number, is_premium = user
            print(f"Found user: {phone_number} (ID: {user_id}, Currently Premium: {is_premium})")
            
            # Update to premium
            cursor.execute("""
                UPDATE users 
                SET is_premium = 1, premium_expiry_date = ?
                WHERE phone_number = ?
            """, (expiry_date, phone))
            print(f"  -> Set as PREMIUM until {expiry_date}")
            updated_count += 1
    
    # Also try LIKE match for partial numbers
    for phone in ["9666217990", "6301049914"]:
        cursor.execute("SELECT id, phone_number, is_premium FROM users WHERE phone_number LIKE ?", (f"%{phone}%",))
        users = cursor.fetchall()
        for user in users:
            user_id, phone_number, is_premium = user
            if not is_premium:
                print(f"Found user (LIKE match): {phone_number} (ID: {user_id})")
                cursor.execute("""
                    UPDATE users 
                    SET is_premium = 1, premium_expiry_date = ?
                    WHERE id = ?
                """, (expiry_date, user_id))
                print(f"  -> Set as PREMIUM until {expiry_date}")
                updated_count += 1
    
    conn.commit()
    
    # Verify the updates
    print(f"\n--- Verification (Updated {updated_count} users) ---")
    cursor.execute("SELECT id, phone_number, is_premium, premium_expiry_date FROM users WHERE is_premium = 1")
    premium_users = cursor.fetchall()
    print(f"Total premium users: {len(premium_users)}")
    for user in premium_users:
        print(f"  {user}")
    
    conn.close()

if __name__ == "__main__":
    set_premium_users()

