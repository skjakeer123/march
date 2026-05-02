"""
Database setup and models for the insurance policy application.
"""
import sqlite3
import json
import os
from typing import List, Dict, Any, Optional
from pathlib import Path

# Get the project root directory (parent of backend/)
_PROJECT_ROOT = Path(__file__).parent.parent.absolute()

class PolicyDatabase:
    def __init__(self, db_path: str = "policies.db"):
        # Use absolute path based on project root to ensure consistent database location
        if not os.path.isabs(db_path):
            self.db_path = str(_PROJECT_ROOT / db_path)
        else:
            self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the database with required tables."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create policies table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS policies (
                id TEXT PRIMARY KEY,
                provider_name TEXT NOT NULL,
                plan_name TEXT NOT NULL,
                policy_category TEXT NOT NULL,
                product_uin TEXT,
                provider_id TEXT,
                claim_settlement_ratio REAL,
                solvency_ratio REAL,
                network_hospitals_count INTEGER,
                sum_insured_options TEXT, -- JSON array
                payment_modes TEXT, -- JSON array
                base_premium REAL,
                is_tax_benefit_eligible BOOLEAN,
                room_rent_limit_type TEXT,
                room_rent_description TEXT,
                icu_limit_type TEXT,
                icu_description TEXT,
                pre_hospitalization_days INTEGER,
                post_hospitalization_days INTEGER,
                daycare_covered BOOLEAN,
                ambulance_covered BOOLEAN,
                ambulance_limit INTEGER,
                no_claim_bonus_available BOOLEAN,
                restoration_benefit_available BOOLEAN,
                maternity_covered BOOLEAN,
                maternity_waiting_period INTEGER,
                waiting_period_initial INTEGER,
                waiting_period_specific_ailments INTEGER,
                waiting_period_pre_existing INTEGER,
                co_payment_applicable BOOLEAN,
                co_payment_details TEXT,
                raw_json TEXT, -- Store complete JSON for complex queries
                source_file TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create indexes for performance optimization
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_provider_name ON policies(provider_name)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_policy_category ON policies(policy_category)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_maternity_covered ON policies(maternity_covered)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_daycare_covered ON policies(daycare_covered)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_claim_ratio ON policies(claim_settlement_ratio)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_network_hospitals ON policies(network_hospitals_count)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_created_at ON policies(created_at)")

        # Table for structured section summaries per policy
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS policy_section_summaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                policy_id TEXT NOT NULL,
                section_name TEXT NOT NULL,
                summary TEXT NOT NULL,
                metadata TEXT,
                UNIQUE(policy_id, section_name)
            )
        """)

        # Table for semantic search chunks with embeddings
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS policy_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                policy_id TEXT NOT NULL,
                section_name TEXT,
                chunk_text TEXT NOT NULL,
                chunk_index INTEGER,
                embedding BLOB,
                metadata TEXT,
                UNIQUE(policy_id, chunk_index)
            )
        """)

        # Create indexes for chunks table
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_chunks_policy_id ON policy_chunks(policy_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_chunks_section ON policy_chunks(section_name)")

        # Create index for summaries table
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_summaries_policy_id ON policy_section_summaries(policy_id)")

        # Create users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,               -- UUID or Phone
                phone_number TEXT UNIQUE,          -- From OTP Login
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                -- PROFILE
                name TEXT,
                email TEXT,
                age INTEGER,
                gender TEXT,

                -- USAGE TRACKING
                questions_count INTEGER DEFAULT 0, -- Resets monthly
                quota_reset_date TIMESTAMP,        -- The date when questions_count goes back to 0

                -- PAYMENT STATUS
                is_premium BOOLEAN DEFAULT FALSE,
                premium_expiry_date TIMESTAMP      -- Valid until this date
            )
        """)

        # Migrate: add profile columns if missing on existing DBs
        for col, col_type in [('name', 'TEXT'), ('email', 'TEXT'), ('age', 'INTEGER'), ('gender', 'TEXT')]:
            try:
                cursor.execute(f"ALTER TABLE users ADD COLUMN {col} {col_type}")
            except Exception:
                pass  # Column already exists

        # Create transactions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                order_id TEXT PRIMARY KEY,         -- Razorpay Order ID
                payment_id TEXT,                   -- Razorpay Payment ID (filled after success)
                user_id TEXT,
                amount INTEGER,                    -- e.g., 29900 (paise)
                status TEXT,                       -- 'created', 'paid', 'failed'
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)

        # Create chat_sessions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                title TEXT,
                messages TEXT, -- JSON string
                context TEXT, -- JSON string for policy context
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        
        # Add missing columns to users table (migration)
        cursor.execute("PRAGMA table_info(users)")
        columns = [row[1] for row in cursor.fetchall()]
        
        if 'name' not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN name TEXT")
        if 'email' not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN email TEXT")
        if 'age' not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN age INTEGER")
        if 'gender' not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN gender TEXT")

        # Add missing columns to chat_sessions table (migration)
        cursor.execute("PRAGMA table_info(chat_sessions)")
        chat_columns = [row[1] for row in cursor.fetchall()]

        if 'context' not in chat_columns:
            cursor.execute("ALTER TABLE chat_sessions ADD COLUMN context TEXT")

        # Create feedback table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                feedback_text TEXT NOT NULL,
                rating INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)

        # Create custom_prompts table for persistent prompt storage
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS custom_prompts (
                prompt_name TEXT PRIMARY KEY,
                prompt_text TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_by TEXT
            )
        """)

        # Create prompt_history table for version tracking
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS prompt_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt_name TEXT NOT NULL,
                prompt_text TEXT NOT NULL,
                version INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by TEXT,
                action TEXT,
                UNIQUE(prompt_name, version)
            )
        """)

        # Create index for prompt history queries
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_prompt_history_name ON prompt_history(prompt_name)")

        # Create policy_premiums table for premium data
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS policy_premiums (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                policy_id TEXT NOT NULL,
                provider_name TEXT NOT NULL,
                plan_name TEXT NOT NULL,
                coverage_amount INTEGER,
                monthly_premium INTEGER,
                annual_premium INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(policy_id) REFERENCES policies(id)
            )
        """)

        # Create indexes for policy_premiums table
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_premiums_policy_id ON policy_premiums(policy_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_premiums_provider ON policy_premiums(provider_name)")

        conn.commit()
        conn.close()
    
    # --- User Management Methods ---

    def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user by ID."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_user_by_phone(self, phone: str) -> Optional[Dict[str, Any]]:
        """Get user by phone number."""
        print(f"[DB] get_user_by_phone called - phone: '{phone}'")
        print(f"[DB] Database path: {self.db_path}")
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE phone_number = ?", (phone,))
        row = cursor.fetchone()
        conn.close()
        result = dict(row) if row else None
        print(f"[DB] get_user_by_phone result: {result}")
        return result

    def create_user(self, user_id: str, phone: str) -> Dict[str, Any]:
        """Create a new user."""
        import datetime
        print(f"[DB] create_user called - user_id: {user_id}, phone: '{phone}'")
        print(f"[DB] Database path: {self.db_path}")
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Set initial quota reset date to 30 days from now
        reset_date = (datetime.datetime.now() + datetime.timedelta(days=30)).isoformat()
        
        cursor.execute("""
            INSERT INTO users (id, phone_number, quota_reset_date)
            VALUES (?, ?, ?)
        """, (user_id, phone, reset_date))
        
        conn.commit()
        conn.close()
        return self.get_user(user_id)
    
    def update_user_profile(self, user_id: str, name: str, email: str, age: int, gender: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Update user profile details."""
        print(f"[DB] update_user_profile called - user_id: {user_id}, name: {name}, age: {age}, gender: {gender}")
        print(f"[DB] Database path: {self.db_path}")
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE users
            SET name = ?, email = ?, age = ?, gender = ?
            WHERE id = ?
        """, (name, email, age, gender, user_id))
        rows_affected = cursor.rowcount
        print(f"[DB] UPDATE rows affected: {rows_affected}")
        conn.commit()
        conn.close()
        result = self.get_user(user_id)
        print(f"[DB] After update, get_user returned: {result}")
        return result

    def update_usage(self, user_id: str, count: int, reset_date: Optional[str] = None) -> None:
        """Update user question count and optionally reset date."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if reset_date:
            cursor.execute("""
                UPDATE users 
                SET questions_count = ?, quota_reset_date = ?
                WHERE id = ?
            """, (count, reset_date, user_id))
        else:
            cursor.execute("""
                UPDATE users 
                SET questions_count = ?
                WHERE id = ?
            """, (count, user_id))
            
        conn.commit()
        conn.close()
    
    def increment_question_count(self, user_id: str) -> int:
        """Atomic increment of question count."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE users 
            SET questions_count = questions_count + 1
            WHERE id = ?
            RETURNING questions_count
        """, (user_id,))
        result = cursor.fetchone()
        conn.commit()
        conn.close()
        return result[0] if result else 0

    def set_premium_status(self, user_id: str, is_premium: bool, expiry_date: str) -> None:
        """Set premium status for user."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE users 
            SET is_premium = ?, premium_expiry_date = ?
            WHERE id = ?
        """, (is_premium, expiry_date, user_id))
        conn.commit()
        conn.close()

    def save_chat_session(self, session_id: str, user_id: str, title: str, messages: List[Dict[str, Any]], context: Optional[Dict[str, Any]] = None) -> None:
        """Save or update a chat session."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        messages_json = json.dumps(messages)
        context_json = json.dumps(context) if context else None
        cursor.execute("""
            INSERT INTO chat_sessions (id, user_id, title, messages, context, updated_at)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                messages = excluded.messages,
                context = excluded.context,
                updated_at = CURRENT_TIMESTAMP
        """, (session_id, user_id, title, messages_json, context_json))
        conn.commit()
        conn.close()

    def get_user_chat_sessions(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all chat sessions for a user."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM chat_sessions
            WHERE user_id = ?
            ORDER BY updated_at DESC
        """, (user_id,))
        rows = cursor.fetchall()
        conn.close()

        sessions = []
        for row in rows:
            session = dict(row)
            session['messages'] = json.loads(session['messages'])
            session['context'] = json.loads(session['context']) if session.get('context') else {}
            sessions.append(session)
        return sessions

    # --- Feedback Methods ---

    def save_feedback(self, user_id: Optional[str], feedback_text: str, rating: Optional[int] = None) -> int:
        """Save user feedback to the database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO feedback (user_id, feedback_text, rating)
            VALUES (?, ?, ?)
        """, (user_id, feedback_text, rating))
        feedback_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return feedback_id

    def get_all_feedback(self) -> List[Dict[str, Any]]:
        """Get all feedback entries."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("""
            SELECT f.*, u.phone as user_phone, u.name as user_name
            FROM feedback f
            LEFT JOIN users u ON f.user_id = u.id
            ORDER BY f.created_at DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    # --- Transaction Methods ---

    def create_transaction(self, order_id: str, user_id: str, amount: int) -> None:
        """Create a new transaction record."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO transactions (order_id, user_id, amount, status)
            VALUES (?, ?, ?, 'created')
        """, (order_id, user_id, amount))
        conn.commit()
        conn.close()

    def update_transaction(self, order_id: str, payment_id: str, status: str) -> None:
        """Update transaction status."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE transactions 
            SET payment_id = ?, status = ?
            WHERE order_id = ?
        """, (payment_id, status, order_id))
        conn.commit()
        conn.close()

    def load_policy_from_json(self, json_file_path: str) -> bool:
        """Load a single policy from JSON file into the database."""
        try:
            with open(json_file_path, 'r', encoding='utf-8') as f:
                policy_data = json.load(f)
            
            # Extract key fields for easy querying
            provider_info = policy_data.get('provider_information', {})
            policy_id_info = policy_data.get('policy_identification', {})
            core_financials = policy_data.get('core_financials_and_terms', {})
            coverage = policy_data.get('coverage_and_benefits', {})
            conditions = policy_data.get('conditions_and_cost_sharing', {})
            
            # Prepare data for insertion
            policy_record = {
                'id': policy_id_info.get('policy_id', f"policy_{Path(json_file_path).stem}"),
                'provider_name': provider_info.get('provider_name', ''),
                'plan_name': policy_id_info.get('plan_name', ''),
                'policy_category': policy_id_info.get('policy_category', ''),
                'product_uin': policy_id_info.get('product_uin', ''),
                'provider_id': provider_info.get('provider_id', ''),
                'claim_settlement_ratio': provider_info.get('claim_settlement_ratio', 0.0),
                'solvency_ratio': provider_info.get('solvency_ratio', 0.0),
                'network_hospitals_count': provider_info.get('network_hospitals_count', 0),
                'sum_insured_options': json.dumps(core_financials.get('sum_insured_options', [])),
                'payment_modes': json.dumps(core_financials.get('premium_details', {}).get('payment_modes', [])),
                'base_premium': core_financials.get('premium_details', {}).get('base_premium_for_standard_profile', 0.0),
                'is_tax_benefit_eligible': core_financials.get('is_tax_benefit_eligible_80d', False),
                'room_rent_limit_type': coverage.get('room_rent_limits', {}).get('limit_type', ''),
                'room_rent_description': coverage.get('room_rent_limits', {}).get('description', ''),
                'icu_limit_type': coverage.get('icu_charge_limits', {}).get('limit_type', ''),
                'icu_description': coverage.get('icu_charge_limits', {}).get('description', ''),
                'pre_hospitalization_days': coverage.get('in_patient_hospitalization', {}).get('pre_hospitalization_days_covered', 0),
                'post_hospitalization_days': coverage.get('in_patient_hospitalization', {}).get('post_hospitalization_days_covered', 0),
                'daycare_covered': coverage.get('daycare_procedures', {}).get('is_covered', False),
                'ambulance_covered': coverage.get('ambulance_cover', {}).get('is_covered', False),
                'ambulance_limit': coverage.get('ambulance_cover', {}).get('limit_per_hospitalization', 0),
                'no_claim_bonus_available': coverage.get('no_claim_bonus', {}).get('is_available', False),
                'restoration_benefit_available': coverage.get('restoration_benefit', {}).get('is_available', False),
                'maternity_covered': coverage.get('maternity_cover', {}).get('is_available', False),
                'maternity_waiting_period': coverage.get('maternity_cover', {}).get('waiting_period_months', 0),
                'waiting_period_initial': conditions.get('waiting_periods', {}).get('initial_period_days', 0),
                'waiting_period_specific_ailments': conditions.get('waiting_periods', {}).get('specific_ailments_period_years', 0),
                'waiting_period_pre_existing': conditions.get('waiting_periods', {}).get('pre_existing_diseases_period_years', 0),
                'co_payment_applicable': conditions.get('co_payment', {}).get('is_applicable', False),
                'co_payment_details': conditions.get('co_payment', {}).get('details', ''),
                'raw_json': json.dumps(policy_data),
                'source_file': json_file_path
            }
            
            # Insert into database
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Use INSERT OR REPLACE to handle duplicates
            cursor.execute("""
                INSERT OR REPLACE INTO policies (
                    id, provider_name, plan_name, policy_category, product_uin, provider_id,
                    claim_settlement_ratio, solvency_ratio, network_hospitals_count,
                    sum_insured_options, payment_modes, base_premium, is_tax_benefit_eligible,
                    room_rent_limit_type, room_rent_description, icu_limit_type, icu_description,
                    pre_hospitalization_days, post_hospitalization_days, daycare_covered,
                    ambulance_covered, ambulance_limit, no_claim_bonus_available,
                    restoration_benefit_available, maternity_covered, maternity_waiting_period,
                    waiting_period_initial, waiting_period_specific_ailments, waiting_period_pre_existing,
                    co_payment_applicable, co_payment_details, raw_json, source_file
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
            """, tuple(policy_record.values()))
            
            conn.commit()
            conn.close()
            
            print(f"✅ Successfully loaded policy: {policy_record['plan_name']}")
            return True
            
        except Exception as e:
            print(f"❌ Error loading {json_file_path}: {str(e)}")
            return False
    
    def load_all_policies_from_directory(self, directory_path: str) -> int:
        """Load all extracted JSON files from a directory."""
        loaded_count = 0
        directory = Path(directory_path)
        
        # Look for *_extracted.json files
        for json_file in directory.glob("*_extracted.json"):
            if self.load_policy_from_json(str(json_file)):
                loaded_count += 1
        
        return loaded_count

    # --- New methods for summaries and chunks ---

    def upsert_section_summaries(self, policy_id: str, summaries: Dict[str, Dict[str, Any]]) -> None:
        """Store structured summaries for policy sections."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        for section, data in summaries.items():
            summary_text = data.get("summary", "")
            metadata = json.dumps({k: v for k, v in data.items() if k != "summary"})
            cursor.execute(
                """
                INSERT INTO policy_section_summaries (policy_id, section_name, summary, metadata)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(policy_id, section_name) DO UPDATE SET
                    summary=excluded.summary,
                    metadata=excluded.metadata
                """,
                (policy_id, section, summary_text, metadata)
            )

        conn.commit()
        conn.close()

    def upsert_policy_chunks(self, policy_id: str, chunks: List[Dict[str, Any]]) -> None:
        """Store semantic chunks with embeddings for a policy."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        for chunk in chunks:
            section = chunk.get("section_name")
            text = chunk.get("chunk_text", "")
            index = chunk.get("chunk_index")
            embedding = chunk.get("embedding")
            metadata = json.dumps(chunk.get("metadata", {}))

            cursor.execute(
                """
                INSERT INTO policy_chunks (policy_id, section_name, chunk_text, chunk_index, embedding, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(policy_id, chunk_index) DO UPDATE SET
                    section_name=excluded.section_name,
                    chunk_text=excluded.chunk_text,
                    embedding=excluded.embedding,
                    metadata=excluded.metadata
                """,
                (policy_id, section, text, index, embedding, metadata)
            )

        conn.commit()
        conn.close()

    def get_section_summaries(self, policy_id: str) -> Dict[str, Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute(
            "SELECT section_name, summary, metadata FROM policy_section_summaries WHERE policy_id = ?",
            (policy_id,)
        )
        rows = cursor.fetchall()
        conn.close()

        summaries = {}
        for row in rows:
            metadata = json.loads(row["metadata"]) if row["metadata"] else {}
            summaries[row["section_name"]] = {"summary": row["summary"], **metadata}
        return summaries

    def get_chunks_for_policy(self, policy_id: str) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute(
            "SELECT section_name, chunk_text, chunk_index, embedding, metadata FROM policy_chunks WHERE policy_id = ? ORDER BY chunk_index",
            (policy_id,)
        )
        rows = cursor.fetchall()
        conn.close()

        result = []
        for row in rows:
            embedding = row["embedding"]
            metadata = json.loads(row["metadata"]) if row["metadata"] else {}
            result.append({
                "section_name": row["section_name"],
                "chunk_text": row["chunk_text"],
                "chunk_index": row["chunk_index"],
                "embedding": embedding,
                "metadata": metadata
            })
        return result
    
    def get_all_policies(self) -> List[Dict[str, Any]]:
        """Get all policies from the database."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # This allows us to access columns by name
        cursor = conn.cursor()

        cursor.execute("""
            SELECT p.*,
                   pf.claim_settlement_ratio AS csr_text, pf.hospital_network, pf.room_rent, pf.copayment,
                   pf.restoration_benefit, pf.pre_post_hospitalization_coverage,
                   pf.waiting_period, pf.no_claim_bonus, pf.disease_sub_limits,
                   pf.alternate_treatment_coverage, pf.maternity_care, pf.newborn_care,
                   pf.health_checkups, pf.domiciliary, pf.outpatient_department,
                   pf.lifelong_renewal, pf.critical_illness_rider, pf.accident_disability_rider,
                   pf.extraction_source, pf.confidence_score
            FROM policies p
            LEFT JOIN policy_features pf ON p.id = pf.policy_id
        """)
        rows = cursor.fetchall()
        conn.close()

        policies = []
        for row in rows:
            policy = dict(row)
            # Parse JSON fields
            policy['sum_insured_options'] = json.loads(policy['sum_insured_options'])
            policy['payment_modes'] = json.loads(policy['payment_modes'])
            policies.append(policy)

        return policies
    
    def get_policy_by_id(self, policy_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific policy by ID."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT p.*,
                   pf.claim_settlement_ratio AS csr_text, pf.hospital_network, pf.room_rent, pf.copayment,
                   pf.restoration_benefit, pf.pre_post_hospitalization_coverage,
                   pf.waiting_period, pf.no_claim_bonus, pf.disease_sub_limits,
                   pf.alternate_treatment_coverage, pf.maternity_care, pf.newborn_care,
                   pf.health_checkups, pf.domiciliary, pf.outpatient_department,
                   pf.lifelong_renewal, pf.critical_illness_rider, pf.accident_disability_rider,
                   pf.extraction_source, pf.confidence_score
            FROM policies p
            LEFT JOIN policy_features pf ON p.id = pf.policy_id
            WHERE p.id = ?
        """, (policy_id,))
        row = cursor.fetchone()
        conn.close()

        if row:
            policy = dict(row)
            policy['sum_insured_options'] = json.loads(policy['sum_insured_options'])
            policy['payment_modes'] = json.loads(policy['payment_modes'])
            policy['raw_json'] = json.loads(policy['raw_json'])
            return policy

        return None
    
    def search_policies(self, 
                       provider_name: Optional[str] = None,
                       policy_category: Optional[str] = None,
                       min_sum_insured: Optional[int] = None,
                       max_premium: Optional[float] = None,
                       maternity_required: Optional[bool] = None,
                       daycare_required: Optional[bool] = None) -> List[Dict[str, Any]]:
        """Search policies with various filters."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = "SELECT * FROM policies WHERE 1=1"
        params = []
        
        if provider_name:
            query += " AND provider_name LIKE ?"
            params.append(f"%{provider_name}%")
        
        if policy_category:
            query += " AND policy_category = ?"
            params.append(policy_category)
        
        if maternity_required is not None:
            query += " AND maternity_covered = ?"
            params.append(maternity_required)
        
        if daycare_required is not None:
            query += " AND daycare_covered = ?"
            params.append(daycare_required)
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        policies = []
        for row in rows:
            policy = dict(row)
            policy['sum_insured_options'] = json.loads(policy['sum_insured_options'])
            policy['payment_modes'] = json.loads(policy['payment_modes'])
            
            # Apply additional filters that require JSON parsing
            if min_sum_insured and policy['sum_insured_options']:
                if max(policy['sum_insured_options']) < min_sum_insured:
                    continue
            
            policies.append(policy)
        
        return policies
    
    def get_policy_statistics(self) -> Dict[str, Any]:
        """Get statistics about the policies in the database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {}
        
        # Total policies
        cursor.execute("SELECT COUNT(*) FROM policies")
        stats['total_policies'] = cursor.fetchone()[0]
        
        # Policies by category
        cursor.execute("SELECT policy_category, COUNT(*) FROM policies GROUP BY policy_category")
        stats['by_category'] = dict(cursor.fetchall())
        
        # Providers
        cursor.execute("SELECT COUNT(DISTINCT provider_name) FROM policies")
        stats['total_providers'] = cursor.fetchone()[0]
        
        # Average claim settlement ratio
        cursor.execute("SELECT AVG(claim_settlement_ratio) FROM policies WHERE claim_settlement_ratio > 0")
        result = cursor.fetchone()[0]
        stats['avg_claim_settlement_ratio'] = result if result else 0
        
        conn.close()
        return stats

    # --- Prompt Management Methods ---

    def get_custom_prompt(self, prompt_name: str) -> Optional[str]:
        """Get custom prompt text if exists."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT prompt_text FROM custom_prompts WHERE prompt_name = ?", (prompt_name,))
        row = cursor.fetchone()
        conn.close()
        return row[0] if row else None

    def get_all_custom_prompts(self) -> Dict[str, str]:
        """Get all custom prompts."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT prompt_name, prompt_text FROM custom_prompts")
        rows = cursor.fetchall()
        conn.close()
        return {row[0]: row[1] for row in rows}

    def save_custom_prompt(self, prompt_name: str, prompt_text: str, user_id: Optional[str] = None) -> int:
        """Save custom prompt and record history. Returns version number."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Get next version number
        cursor.execute(
            "SELECT COALESCE(MAX(version), 0) + 1 FROM prompt_history WHERE prompt_name = ?",
            (prompt_name,)
        )
        version = cursor.fetchone()[0]

        # Upsert into custom_prompts
        cursor.execute("""
            INSERT INTO custom_prompts (prompt_name, prompt_text, updated_at, updated_by)
            VALUES (?, ?, CURRENT_TIMESTAMP, ?)
            ON CONFLICT(prompt_name) DO UPDATE SET
                prompt_text = excluded.prompt_text,
                updated_at = CURRENT_TIMESTAMP,
                updated_by = excluded.updated_by
        """, (prompt_name, prompt_text, user_id))

        # Record in history
        cursor.execute("""
            INSERT INTO prompt_history (prompt_name, prompt_text, version, created_by, action)
            VALUES (?, ?, ?, ?, 'updated')
        """, (prompt_name, prompt_text, version, user_id))

        conn.commit()
        conn.close()
        return version

    def delete_custom_prompt(self, prompt_name: str, user_id: Optional[str] = None) -> bool:
        """Delete custom prompt (reset to default). Records in history."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Check if exists
        cursor.execute("SELECT 1 FROM custom_prompts WHERE prompt_name = ?", (prompt_name,))
        if not cursor.fetchone():
            conn.close()
            return False

        # Get next version number for history
        cursor.execute(
            "SELECT COALESCE(MAX(version), 0) + 1 FROM prompt_history WHERE prompt_name = ?",
            (prompt_name,)
        )
        version = cursor.fetchone()[0]

        # Delete from active prompts
        cursor.execute("DELETE FROM custom_prompts WHERE prompt_name = ?", (prompt_name,))

        # Record reset in history
        cursor.execute("""
            INSERT INTO prompt_history (prompt_name, prompt_text, version, created_by, action)
            VALUES (?, '[RESET TO DEFAULT]', ?, ?, 'reset')
        """, (prompt_name, version, user_id))

        conn.commit()
        conn.close()
        return True

    def get_prompt_history(self, prompt_name: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get version history for a prompt."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT version, prompt_text, created_at, created_by, action
            FROM prompt_history
            WHERE prompt_name = ?
            ORDER BY version DESC
            LIMIT ?
        """, (prompt_name, limit))

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def restore_prompt_version(self, prompt_name: str, version: int, user_id: Optional[str] = None) -> bool:
        """Restore a specific version of a prompt."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Get the version to restore
        cursor.execute(
            "SELECT prompt_text FROM prompt_history WHERE prompt_name = ? AND version = ?",
            (prompt_name, version)
        )
        row = cursor.fetchone()
        if not row:
            conn.close()
            return False

        prompt_text = row[0]
        conn.close()

        # Save as new version (this will create a new history entry)
        self.save_custom_prompt(prompt_name, prompt_text, user_id)
        return True

    # --- Premium Management Methods ---

    def get_premiums_for_policy(self, policy_id: str) -> List[Dict[str, Any]]:
        """Get all premium options for a policy."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, policy_id, provider_name, plan_name, coverage_amount,
                   monthly_premium, annual_premium, created_at
            FROM policy_premiums
            WHERE policy_id = ?
            ORDER BY coverage_amount ASC
        """, (policy_id,))

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_all_premiums(self) -> List[Dict[str, Any]]:
        """Get all premium data."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, policy_id, provider_name, plan_name, coverage_amount,
                   monthly_premium, annual_premium, created_at
            FROM policy_premiums
            ORDER BY provider_name, plan_name, coverage_amount
        """)

        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def add_premium(self, policy_id: str, provider_name: str, plan_name: str,
                    coverage_amount: int, monthly_premium: int, annual_premium: int) -> int:
        """Add a premium option for a policy. Returns the inserted ID."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO policy_premiums (policy_id, provider_name, plan_name,
                                         coverage_amount, monthly_premium, annual_premium)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (policy_id, provider_name, plan_name, coverage_amount, monthly_premium, annual_premium))

        inserted_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return inserted_id

    def delete_premiums_for_policy(self, policy_id: str) -> int:
        """Delete all premiums for a policy. Returns number of deleted rows."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM policy_premiums WHERE policy_id = ?", (policy_id,))
        deleted_count = cursor.rowcount

        conn.commit()
        conn.close()
        return deleted_count

    def get_lowest_premium_for_policy(self, policy_id: str) -> Optional[Dict[str, Any]]:
        """Get the lowest monthly premium option for a policy."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, policy_id, provider_name, plan_name, coverage_amount,
                   monthly_premium, annual_premium, created_at
            FROM policy_premiums
            WHERE policy_id = ?
            ORDER BY monthly_premium ASC
            LIMIT 1
        """, (policy_id,))

        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    # --- Chat History Delete Methods ---

    def delete_chat_session(self, session_id: str, user_id: str) -> bool:
        """Delete a single chat session for a user."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM chat_sessions
            WHERE id = ? AND user_id = ?
        """, (session_id, user_id))

        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    def delete_all_chat_sessions(self, user_id: str) -> int:
        """Delete all chat sessions for a user. Returns number of deleted sessions."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM chat_sessions WHERE user_id = ?", (user_id,))
        deleted_count = cursor.rowcount

        conn.commit()
        conn.close()
        return deleted_count


class PolicyDatabaseV2:
    """
    Database class for V2 schema with JSON-hybrid structure.
    Uses indexed columns for fast queries and JSON columns for complex data.
    """

    def __init__(self, db_path: str = "policies_v2.db"):
        # Use absolute path based on project root to ensure consistent database location
        if not os.path.isabs(db_path):
            self.db_path = str(_PROJECT_ROOT / db_path)
        else:
            self.db_path = db_path

    def get_connection(self) -> sqlite3.Connection:
        """Get database connection with row factory."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_all_policies(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Get all policies with pagination."""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM policies_v2
            ORDER BY provider_name, plan_name
            LIMIT ? OFFSET ?
        """, (limit, offset))

        rows = cursor.fetchall()
        conn.close()

        return [self._row_to_dict(row) for row in rows]

    def get_policy_names_list(self) -> List[Dict[str, str]]:
        """Get lightweight list of all policy names and IDs for routing."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT policy_id, plan_name, provider_name FROM policies_v2 ORDER BY provider_name, plan_name"
        )
        rows = cursor.fetchall()
        conn.close()
        return [{"policy_id": row[0], "plan_name": row[1], "provider_name": row[2]} for row in rows]

    def get_policy_by_id(self, policy_id: str) -> Optional[Dict[str, Any]]:
        """Get a single policy by policy_id."""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM policies_v2 WHERE policy_id = ?", (policy_id,))
        row = cursor.fetchone()
        conn.close()

        return self._row_to_dict(row) if row else None

    def search_policies(self,
                        provider_name: Optional[str] = None,
                        policy_category: Optional[str] = None,
                        min_sum_insured: Optional[int] = None,
                        max_sum_insured: Optional[int] = None,
                        has_maternity: Optional[bool] = None,
                        has_opd: Optional[bool] = None,
                        min_csr: Optional[float] = None,
                        min_hospitals: Optional[int] = None,
                        limit: int = 50) -> List[Dict[str, Any]]:
        """Search policies with various filters."""
        conn = self.get_connection()
        cursor = conn.cursor()

        query = "SELECT * FROM policies_v2 WHERE 1=1"
        params = []

        if provider_name:
            query += " AND provider_name LIKE ?"
            params.append(f"%{provider_name}%")

        if policy_category:
            query += " AND policy_category = ?"
            params.append(policy_category)

        if min_sum_insured:
            query += " AND sum_insured_max >= ?"
            params.append(min_sum_insured)

        if max_sum_insured:
            query += " AND sum_insured_min <= ?"
            params.append(max_sum_insured)

        if has_maternity is not None:
            query += " AND has_maternity_cover = ?"
            params.append(1 if has_maternity else 0)

        if has_opd is not None:
            query += " AND has_opd_cover = ?"
            params.append(1 if has_opd else 0)

        if min_csr:
            query += " AND claim_settlement_ratio >= ?"
            params.append(min_csr)

        if min_hospitals:
            query += " AND network_hospitals_count >= ?"
            params.append(min_hospitals)

        query += " ORDER BY claim_settlement_ratio DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        return [self._row_to_dict(row) for row in rows]

    def search_by_text(self, search_text: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Full-text search on plan names and provider names."""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Use FTS5 for full-text search
        cursor.execute("""
            SELECT p.* FROM policies_v2 p
            JOIN policies_v2_fts fts ON p.id = fts.rowid
            WHERE policies_v2_fts MATCH ?
            LIMIT ?
        """, (search_text, limit))

        rows = cursor.fetchall()
        conn.close()

        return [self._row_to_dict(row) for row in rows]

    def get_policies_by_provider(self, provider_name: str) -> List[Dict[str, Any]]:
        """Get all policies from a specific provider."""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM policies_v2
            WHERE provider_name LIKE ?
            ORDER BY plan_name
        """, (f"%{provider_name}%",))

        rows = cursor.fetchall()
        conn.close()

        return [self._row_to_dict(row) for row in rows]

    def get_top_policies_by_csr(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top policies by claim settlement ratio."""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM policies_v2
            WHERE claim_settlement_ratio IS NOT NULL
            ORDER BY claim_settlement_ratio DESC
            LIMIT ?
        """, (limit,))

        rows = cursor.fetchall()
        conn.close()

        return [self._row_to_dict(row) for row in rows]

    def get_policies_with_maternity(self, max_waiting_months: int = 48) -> List[Dict[str, Any]]:
        """Get policies with maternity coverage."""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM policies_v2
            WHERE has_maternity_cover = 1
            AND (maternity_waiting_months IS NULL OR maternity_waiting_months <= ?)
            ORDER BY maternity_waiting_months ASC, claim_settlement_ratio DESC
        """, (max_waiting_months,))

        rows = cursor.fetchall()
        conn.close()

        return [self._row_to_dict(row) for row in rows]

    def compare_policies(self, policy_ids: List[str]) -> List[Dict[str, Any]]:
        """Get multiple policies for comparison."""
        if not policy_ids:
            return []

        conn = self.get_connection()
        cursor = conn.cursor()

        placeholders = ','.join(['?' for _ in policy_ids])
        cursor.execute(f"""
            SELECT * FROM policies_v2
            WHERE policy_id IN ({placeholders})
        """, policy_ids)

        rows = cursor.fetchall()
        conn.close()

        return [self._row_to_dict(row) for row in rows]

    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics."""
        conn = self.get_connection()
        cursor = conn.cursor()

        stats = {}

        # Total policies
        cursor.execute("SELECT COUNT(*) FROM policies_v2")
        stats['total_policies'] = cursor.fetchone()[0]

        # Unique providers
        cursor.execute("SELECT COUNT(DISTINCT provider_name) FROM policies_v2")
        stats['total_providers'] = cursor.fetchone()[0]

        # Policies by category
        cursor.execute("SELECT policy_category, COUNT(*) FROM policies_v2 GROUP BY policy_category")
        stats['by_category'] = dict(cursor.fetchall())

        # Average CSR
        cursor.execute("SELECT AVG(claim_settlement_ratio) FROM policies_v2 WHERE claim_settlement_ratio IS NOT NULL")
        result = cursor.fetchone()[0]
        stats['avg_claim_settlement_ratio'] = round(result, 2) if result else 0

        # Average network hospitals
        cursor.execute("SELECT AVG(network_hospitals_count) FROM policies_v2 WHERE network_hospitals_count IS NOT NULL")
        result = cursor.fetchone()[0]
        stats['avg_network_hospitals'] = int(result) if result else 0

        # Policies with maternity
        cursor.execute("SELECT COUNT(*) FROM policies_v2 WHERE has_maternity_cover = 1")
        stats['policies_with_maternity'] = cursor.fetchone()[0]

        # Policies with OPD
        cursor.execute("SELECT COUNT(*) FROM policies_v2 WHERE has_opd_cover = 1")
        stats['policies_with_opd'] = cursor.fetchone()[0]

        conn.close()
        return stats

    def execute_raw_query(self, query: str, params: tuple = ()) -> List[Dict[str, Any]]:
        """Execute a raw SQL query (for SQL generator)."""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            return [self._row_to_dict(row) for row in rows]
        except Exception as e:
            conn.close()
            raise e

    def get_schema_description(self) -> str:
        """Get a description of the schema for LLM context."""
        return """
Database: policies_v2 (SQLite with JSON support)

Key indexed columns for filtering:
- provider_name (TEXT): Insurance company name
- plan_name (TEXT): Policy plan name
- policy_id (TEXT): Unique policy identifier
- policy_category (TEXT): Category of policy (Individual, Family Floater, etc.)
- claim_settlement_ratio (REAL): CSR percentage (e.g., 95.5)
- solvency_ratio (REAL): Financial solvency ratio
- network_hospitals_count (INTEGER): Number of network hospitals
- sum_insured_min, sum_insured_max (INTEGER): Sum insured range
- premium_value (REAL): Indicative premium amount
- initial_waiting_days (INTEGER): Initial waiting period
- ped_waiting_months (INTEGER): Pre-existing disease waiting period in months
- maternity_waiting_months (INTEGER): Maternity waiting period in months
- room_rent_limit_type (TEXT): 'no_limit', 'percentage', 'fixed_amount'
- copay_applicable (BOOLEAN): Whether copay applies
- copay_base_percentage (REAL): Base copay percentage

Boolean feature flags:
- has_maternity_cover (BOOLEAN)
- has_opd_cover (BOOLEAN)
- has_restoration_benefit (BOOLEAN)
- has_no_claim_bonus (BOOLEAN)
- has_daycare_procedures (BOOLEAN)
- has_domiciliary (BOOLEAN)
- has_air_ambulance (BOOLEAN)
- has_mental_health (BOOLEAN)

JSON columns (use json_extract for queries):
- coverage_benefits: Detailed coverage information
- hospitalization_limits: Room rent, ICU limits, pre/post hospitalization
- waiting_periods: All waiting period details
- no_claim_bonus: NCB increment and max details
- exclusions: List of exclusions
- addons_and_riders: Available add-ons and riders
- full_policy_json: Complete policy document

Example queries:
- SELECT * FROM policies_v2 WHERE claim_settlement_ratio > 90 ORDER BY claim_settlement_ratio DESC
- SELECT * FROM policies_v2 WHERE has_maternity_cover = 1 AND maternity_waiting_months <= 24
- SELECT provider_name, plan_name, network_hospitals_count FROM policies_v2 WHERE network_hospitals_count > 10000
- SELECT * FROM policies_v2 WHERE json_extract(coverage_benefits, '$.hospitalization.ayush_treatment.covered') = 1
"""

    def _row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        """Convert a database row to dictionary, parsing JSON columns."""
        if row is None:
            return None

        result = dict(row)

        # Parse JSON columns
        json_columns = [
            'provider_information', 'policy_identification', 'eligibility_criteria',
            'core_financials', 'hospitalization_limits', 'coverage_benefits',
            'no_claim_bonus', 'waiting_periods', 'cost_sharing', 'disease_sublimits',
            'exclusions', 'addons_and_riders', 'claim_process', 'portability',
            'metadata', 'full_policy_json'
        ]

        for col in json_columns:
            if col in result and result[col]:
                try:
                    result[col] = json.loads(result[col])
                except (json.JSONDecodeError, TypeError):
                    pass  # Keep as-is if not valid JSON

        return result
