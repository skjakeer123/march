import sqlite3
import os
import sys

# Add parent directory to path to import backend modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.database import PolicyDatabase

def check_tables():
    db_path = "policies.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Database file {db_path} not found!")
        return

    print(f"📂 Checking database: {db_path}")
    
    # Initialize DB (this should create tables if they don't exist, based on my changes)
    try:
        db = PolicyDatabase(db_path)
        print("✅ Database connection initialized.")
    except Exception as e:
        print(f"❌ Failed to initialize PolicyDatabase: {e}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check for users table
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    users_table = cursor.fetchone()
    
    if users_table:
        print("✅ 'users' table exists.")
        # Check columns
        cursor.execute("PRAGMA table_info(users)")
        columns = [row[1] for row in cursor.fetchall()]
        print(f"   Columns: {', '.join(columns)}")
        
        required_cols = ['questions_count', 'is_premium', 'quota_reset_date', 'name', 'email', 'age']
        missing = [col for col in required_cols if col not in columns]
        if missing:
            print(f"   ⚠️  WARNING: Missing columns: {missing}")
        else:
            print("   ✅ Schema looks correct.")
            
    else:
        print("❌ 'users' table DOES NOT exist.")

    # Check for transactions table
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='transactions'")
    transactions_table = cursor.fetchone()
    
    if transactions_table:
        print("✅ 'transactions' table exists.")
    else:
        print("❌ 'transactions' table DOES NOT exist.")

    # Check for chat_sessions table
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='chat_sessions'")
    chat_sessions_table = cursor.fetchone()
    
    if chat_sessions_table:
        print("✅ 'chat_sessions' table exists.")
    else:
        print("❌ 'chat_sessions' table DOES NOT exist.")

    conn.close()

if __name__ == "__main__":
    check_tables()
