"""
Pipeline Orchestrator
Coordinates all scrapers, validates data, and updates database
"""

import os
import sys
import json
import logging
import sqlite3
import argparse
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from pathlib import Path

# Add scrapers to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'scrapers'))

from csr_scraper import CSRScraper
from network_hospital_scraper import NetworkHospitalScraper

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/orchestrator.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class DataValidator:
    """Validates scraped data before database update"""

    @staticmethod
    def validate_csr(csr: float) -> Tuple[bool, str]:
        """Validate CSR percentage"""
        if csr is None:
            return False, "CSR is None"
        if not isinstance(csr, (int, float)):
            return False, f"CSR must be numeric, got {type(csr)}"
        if csr < 0 or csr > 100:
            return False, f"CSR must be between 0-100%, got {csr}"
        if csr == 0.0:
            return False, "CSR is 0.0 (likely data error)"
        return True, "Valid"

    @staticmethod
    def validate_hospital_count(count: int) -> Tuple[bool, str]:
        """Validate hospital network count"""
        if count is None:
            return False, "Hospital count is None"
        if not isinstance(count, int):
            return False, f"Hospital count must be integer, got {type(count)}"
        if count <= 0:
            return False, f"Hospital count must be > 0, got {count}"
        if count < 100:
            return False, f"Hospital count suspiciously low: {count}"
        return True, "Valid"

    @staticmethod
    def detect_anomalous_change(old_value: float, new_value: float, threshold: float = 0.20) -> Tuple[bool, str]:
        """Detect if change is anomalously large"""
        if old_value == 0 or old_value is None:
            return False, "No previous value to compare"

        change_pct = abs((new_value - old_value) / old_value)

        if change_pct > threshold:
            return True, f"Change of {change_pct*100:.1f}% exceeds threshold of {threshold*100}%"

        return False, f"Change of {change_pct*100:.1f}% within acceptable range"


class PipelineOrchestrator:
    """Main orchestrator for web scraping pipeline"""

    def __init__(self, db_path: str, dry_run: bool = False):
        """
        Initialize orchestrator

        Args:
            db_path: Path to SQLite database
            dry_run: If True, don't update database
        """
        self.db_path = db_path
        self.dry_run = dry_run
        self.validator = DataValidator()
        self.stats = {
            'csr_updated': 0,
            'network_updated': 0,
            'validation_errors': 0,
            'anomalies_detected': 0
        }

    def get_db_connection(self) -> sqlite3.Connection:
        """Get database connection"""
        return sqlite3.connect(self.db_path)

    def get_policy_list(self) -> List[Dict]:
        """Get list of all policies from database"""
        conn = self.get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, provider_name, plan_name, claim_settlement_ratio, network_hospitals_count
            FROM policies
        """)

        policies = []
        for row in cursor.fetchall():
            policies.append({
                'id': row[0],
                'provider_name': row[1],
                'plan_name': row[2],
                'current_csr': row[3],
                'current_hospital_count': row[4]
            })

        conn.close()
        return policies

    def update_csr_in_db(self, policy_id: str, csr: float, source: str):
        """Update CSR in database"""
        if self.dry_run:
            logger.info(f"[DRY RUN] Would update CSR for {policy_id} to {csr}%")
            return

        conn = self.get_db_connection()
        cursor = conn.cursor()

        # Update policies table
        cursor.execute("""
            UPDATE policies
            SET claim_settlement_ratio = ?
            WHERE id = ?
        """, (csr, policy_id))

        # Update policy_features table
        cursor.execute("""
            UPDATE policy_features
            SET claim_settlement_ratio = ?,
                last_updated = CURRENT_TIMESTAMP,
                extraction_source = 'web_scraping'
            WHERE policy_id = ?
        """, (f"The claim settlement ratio is {csr}% ({source}).", policy_id))

        conn.commit()
        conn.close()

        logger.info(f"Updated CSR for {policy_id} to {csr}%")
        self.stats['csr_updated'] += 1

    def update_hospital_count_in_db(self, policy_id: str, count: int, notes: str):
        """Update hospital network count in database"""
        if self.dry_run:
            logger.info(f"[DRY RUN] Would update hospital count for {policy_id} to {count}")
            return

        conn = self.get_db_connection()
        cursor = conn.cursor()

        # Update policies table
        cursor.execute("""
            UPDATE policies
            SET network_hospitals_count = ?
            WHERE id = ?
        """, (count, policy_id))

        # Update policy_features table
        cursor.execute("""
            UPDATE policy_features
            SET hospital_network = ?,
                last_updated = CURRENT_TIMESTAMP,
                extraction_source = 'web_scraping'
            WHERE policy_id = ?
        """, (notes, policy_id))

        conn.commit()
        conn.close()

        logger.info(f"Updated hospital count for {policy_id} to {count}")
        self.stats['network_updated'] += 1

    def run_csr_update(self):
        """Run CSR scraping and update pipeline"""
        logger.info("="*60)
        logger.info("Starting CSR Update Pipeline")
        logger.info("="*60)

        # Get policy list
        policies = self.get_policy_list()
        logger.info(f"Found {len(policies)} policies to update")

        # Extract unique insurers
        insurers = list(set([p['provider_name'] for p in policies]))

        # Run CSR scraper
        scraper = CSRScraper(use_mcp=True)
        csr_results = scraper.scrape_all_insurers(insurers)

        # Create insurer -> CSR mapping
        csr_map = {r.insurer_name: r for r in csr_results}

        # Update each policy
        for policy in policies:
            insurer_normalized = scraper.normalize_insurer_name(policy['provider_name'])

            if insurer_normalized in csr_map:
                csr_data = csr_map[insurer_normalized]

                # Validate CSR
                is_valid, msg = self.validator.validate_csr(csr_data.csr_percentage)
                if not is_valid:
                    logger.error(f"Validation failed for {policy['id']}: {msg}")
                    self.stats['validation_errors'] += 1
                    continue

                # Check for anomalous change
                if policy['current_csr']:
                    is_anomalous, change_msg = self.validator.detect_anomalous_change(
                        policy['current_csr'],
                        csr_data.csr_percentage
                    )
                    if is_anomalous:
                        logger.warning(f"Anomalous change detected for {policy['id']}: {change_msg}")
                        self.stats['anomalies_detected'] += 1

                # Update database
                self.update_csr_in_db(
                    policy['id'],
                    csr_data.csr_percentage,
                    csr_data.financial_year
                )
            else:
                logger.warning(f"No CSR data found for {policy['provider_name']}")

    def run_network_hospital_update(self):
        """Run network hospital scraping and update pipeline"""
        logger.info("="*60)
        logger.info("Starting Network Hospital Update Pipeline")
        logger.info("="*60)

        # Get policy list
        policies = self.get_policy_list()

        # Extract unique insurers
        insurers = list(set([p['provider_name'] for p in policies]))

        # Run network hospital scraper
        scraper = NetworkHospitalScraper(use_mcp=True)
        hospital_results = scraper.scrape_all_insurers(insurers)

        # Create insurer -> hospital data mapping
        hospital_map = {r.insurer_name: r for r in hospital_results}

        # Update each policy
        for policy in policies:
            insurer_normalized = scraper.normalize_insurer_name(policy['provider_name'])

            if insurer_normalized in hospital_map:
                hospital_data = hospital_map[insurer_normalized]

                # Validate hospital count
                is_valid, msg = self.validator.validate_hospital_count(hospital_data.hospital_count)
                if not is_valid:
                    logger.error(f"Validation failed for {policy['id']}: {msg}")
                    self.stats['validation_errors'] += 1
                    continue

                # Check for anomalous change
                if policy['current_hospital_count']:
                    is_anomalous, change_msg = self.validator.detect_anomalous_change(
                        policy['current_hospital_count'],
                        hospital_data.hospital_count
                    )
                    if is_anomalous:
                        logger.warning(f"Anomalous change detected for {policy['id']}: {change_msg}")
                        self.stats['anomalies_detected'] += 1

                # Update database
                self.update_hospital_count_in_db(
                    policy['id'],
                    hospital_data.hospital_count,
                    hospital_data.notes
                )
            else:
                logger.warning(f"No hospital data found for {policy['provider_name']}")

    def run_full_refresh(self):
        """Run complete pipeline - CSR + Network Hospitals"""
        logger.info("="*60)
        logger.info("Starting FULL REFRESH Pipeline")
        logger.info("="*60)

        self.run_csr_update()
        logger.info("")
        self.run_network_hospital_update()

        self.print_summary()

    def print_summary(self):
        """Print pipeline execution summary"""
        logger.info("")
        logger.info("="*60)
        logger.info("Pipeline Execution Summary")
        logger.info("="*60)
        logger.info(f"CSR records updated:        {self.stats['csr_updated']}")
        logger.info(f"Network records updated:    {self.stats['network_updated']}")
        logger.info(f"Validation errors:          {self.stats['validation_errors']}")
        logger.info(f"Anomalies detected:         {self.stats['anomalies_detected']}")
        logger.info(f"Dry run mode:               {self.dry_run}")
        logger.info("="*60)


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(description='Insurance Policy Web Scraping Pipeline')

    parser.add_argument(
        '--job',
        choices=['csr_update', 'network_update', 'full_refresh'],
        default='full_refresh',
        help='Which job to run'
    )

    parser.add_argument(
        '--db-path',
        default='../policies.db',
        help='Path to SQLite database'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Run without updating database'
    )

    args = parser.parse_args()

    # Create logs directory
    os.makedirs('logs', exist_ok=True)
    os.makedirs('output', exist_ok=True)

    # Initialize orchestrator
    orchestrator = PipelineOrchestrator(
        db_path=args.db_path,
        dry_run=args.dry_run
    )

    # Run selected job
    if args.job == 'csr_update':
        orchestrator.run_csr_update()
    elif args.job == 'network_update':
        orchestrator.run_network_hospital_update()
    elif args.job == 'full_refresh':
        orchestrator.run_full_refresh()

    if args.dry_run:
        logger.info("\n⚠️  DRY RUN MODE - No database changes made")


if __name__ == "__main__":
    main()
