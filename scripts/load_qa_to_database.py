"""
Load generated Q&A from JSON files into the SQLite database
"""
import sqlite3
import json
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

class QADatabaseLoader:
    def __init__(self, db_path: str = "policies.db"):
        self.db_path = db_path
        self.base_dir = Path(__file__).parent.parent
        self.json_dir = self.base_dir / "policy_qa_database" / "json"

    def init_qa_schema(self):
        """Initialize Q&A database schema"""
        schema_file = self.base_dir / "scripts" / "create_qa_database_schema.sql"

        with open(schema_file, 'r') as f:
            schema_sql = f.read()

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Execute schema creation
        for statement in schema_sql.split(';'):
            if statement.strip():
                cursor.execute(statement)

        conn.commit()
        conn.close()

        print("✅ Q&A database schema initialized")

    def normalize_question(self, question: str) -> str:
        """Normalize question for fuzzy matching"""
        # Convert to lowercase
        normalized = question.lower()

        # Remove punctuation
        normalized = re.sub(r'[^\w\s]', '', normalized)

        # Remove extra whitespace
        normalized = ' '.join(normalized.split())

        return normalized

    def extract_keywords(self, question: str) -> list:
        """Extract keywords from question"""
        # Remove common stop words
        stop_words = {'what', 'is', 'the', 'a', 'an', 'in', 'this', 'policy', 'does', 'are', 'there', 'how', 'many', 'of', 'for', 'to', 'and', 'or'}

        words = self.normalize_question(question).split()
        keywords = [w for w in words if w not in stop_words and len(w) > 2]

        return keywords

    def load_qa_from_json(self, json_path: Path):
        """Load Q&A from a single JSON file into database"""
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        policy_id = data['policy_id']
        policy_name = data['policy_name']

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        loaded_count = 0

        for qa in data['qa_pairs']:
            question = qa['question']
            answer = qa['answer']
            question_number = qa['question_number']
            category = qa['category']

            # Normalize question
            question_normalized = self.normalize_question(question)

            # Extract keywords
            keywords = self.extract_keywords(question)
            keywords_json = json.dumps(keywords)

            # Determine answer source
            answer_source = 'gemini'
            if "Information not available" in answer or "Error:" in answer:
                answer_source = 'incomplete'

            # Insert into database
            cursor.execute("""
                INSERT OR REPLACE INTO policy_qa (
                    policy_id, question_number, question, question_category,
                    answer, answer_source, question_normalized, keywords
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                policy_id, question_number, question, category,
                answer, answer_source, question_normalized, keywords_json
            ))

            loaded_count += 1

        conn.commit()
        conn.close()

        print(f"✅ Loaded {loaded_count} Q&A pairs for {policy_name}")

        return loaded_count

    def load_all_qa_files(self):
        """Load all Q&A JSON files into database"""
        print(f"\n🚀 Loading Q&A data into database from: {self.json_dir}")

        json_files = list(self.json_dir.glob("*_qa.json"))

        if not json_files:
            print("❌ No Q&A JSON files found!")
            return

        print(f"📁 Found {len(json_files)} Q&A files")

        total_loaded = 0

        for idx, json_file in enumerate(json_files, 1):
            print(f"\n[{idx}/{len(json_files)}] Loading: {json_file.name}")
            try:
                count = self.load_qa_from_json(json_file)
                total_loaded += count
            except Exception as e:
                print(f"❌ Error loading {json_file.name}: {str(e)}")

        print(f"\n{'='*80}")
        print(f"✅ COMPLETED: Loaded {total_loaded} Q&A pairs from {len(json_files)} policies")
        print(f"{'='*80}")

        # Show statistics
        self.show_statistics()

    def show_statistics(self):
        """Display Q&A database statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Total Q&A pairs
        cursor.execute("SELECT COUNT(*) FROM policy_qa")
        total_qa = cursor.fetchone()[0]

        # Policies with Q&A
        cursor.execute("SELECT COUNT(DISTINCT policy_id) FROM policy_qa")
        policies_with_qa = cursor.fetchone()[0]

        # Q&A by category
        cursor.execute("SELECT question_category, COUNT(*) FROM policy_qa GROUP BY question_category ORDER BY COUNT(*) DESC")
        category_stats = cursor.fetchall()

        conn.close()

        print(f"\n📊 Q&A DATABASE STATISTICS:")
        print(f"   Total Q&A pairs: {total_qa:,}")
        print(f"   Policies covered: {policies_with_qa}")
        print(f"\n   Q&A by Category:")
        for category, count in category_stats:
            print(f"     - {category}: {count:,}")


def main():
    """Main entry point"""
    loader = QADatabaseLoader()

    # Initialize schema
    loader.init_qa_schema()

    # Load all Q&A files
    loader.load_all_qa_files()


if __name__ == "__main__":
    main()
