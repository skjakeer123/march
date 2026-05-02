"""
Automated Scheduler for Web Scraping Pipeline
Runs scraping jobs on a schedule using cron-like syntax
"""

import os
import sys
import time
import logging
import schedule
from datetime import datetime
from pathlib import Path

# Add orchestrator to path
sys.path.insert(0, os.path.dirname(__file__))

from orchestrator import PipelineOrchestrator

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/scheduler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class SchedulerConfig:
    """Configuration for scheduler"""

    # Database path
    DATABASE_PATH = os.getenv('DATABASE_PATH', '../policies.db')

    # Schedule timings (can be overridden via env vars)
    CSR_SCHEDULE = os.getenv('CSR_UPDATE_SCHEDULE', 'monthly')  # Run monthly
    NETWORK_SCHEDULE = os.getenv('NETWORK_UPDATE_SCHEDULE', 'quarterly')  # Run quarterly
    FEATURES_SCHEDULE = os.getenv('FEATURES_UPDATE_SCHEDULE', 'quarterly')  # Run quarterly

    # Email alerts
    ALERT_EMAIL = os.getenv('ALERT_EMAIL', '')
    ALERT_ON_ERRORS = os.getenv('ALERT_ON_ERRORS', 'true').lower() == 'true'


class JobScheduler:
    """Main scheduler class"""

    def __init__(self, db_path: str):
        """Initialize scheduler"""
        self.db_path = db_path
        self.config = SchedulerConfig()

        # Create necessary directories
        os.makedirs('logs', exist_ok=True)
        os.makedirs('output', exist_ok=True)

    def run_csr_update(self):
        """Job: Update CSR data"""
        logger.info("="*60)
        logger.info("SCHEDULED JOB: CSR Update")
        logger.info(f"Started at: {datetime.now()}")
        logger.info("="*60)

        try:
            orchestrator = PipelineOrchestrator(db_path=self.db_path, dry_run=False)
            orchestrator.run_csr_update()
            logger.info("CSR update completed successfully")

        except Exception as e:
            logger.error(f"CSR update failed: {str(e)}", exc_info=True)
            if self.config.ALERT_ON_ERRORS:
                self.send_alert(f"CSR Update Failed: {str(e)}")

    def run_network_hospital_update(self):
        """Job: Update network hospital data"""
        logger.info("="*60)
        logger.info("SCHEDULED JOB: Network Hospital Update")
        logger.info(f"Started at: {datetime.now()}")
        logger.info("="*60)

        try:
            orchestrator = PipelineOrchestrator(db_path=self.db_path, dry_run=False)
            orchestrator.run_network_hospital_update()
            logger.info("Network hospital update completed successfully")

        except Exception as e:
            logger.error(f"Network hospital update failed: {str(e)}", exc_info=True)
            if self.config.ALERT_ON_ERRORS:
                self.send_alert(f"Network Hospital Update Failed: {str(e)}")

    def run_full_refresh(self):
        """Job: Full refresh (CSR + Network Hospitals)"""
        logger.info("="*60)
        logger.info("SCHEDULED JOB: Full Refresh")
        logger.info(f"Started at: {datetime.now()}")
        logger.info("="*60)

        try:
            orchestrator = PipelineOrchestrator(db_path=self.db_path, dry_run=False)
            orchestrator.run_full_refresh()
            logger.info("Full refresh completed successfully")

        except Exception as e:
            logger.error(f"Full refresh failed: {str(e)}", exc_info=True)
            if self.config.ALERT_ON_ERRORS:
                self.send_alert(f"Full Refresh Failed: {str(e)}")

    def send_alert(self, message: str):
        """Send email alert (placeholder)"""
        # In production, implement actual email sending
        logger.warning(f"ALERT: {message}")
        logger.warning(f"Would send alert to: {self.config.ALERT_EMAIL}")

    def setup_schedules(self):
        """Setup all scheduled jobs"""
        logger.info("Setting up scheduled jobs...")

        # CSR Updates - Monthly (1st of each month at 2 AM)
        schedule.every().month.at("02:00").do(self.run_csr_update)
        logger.info("✅ CSR update scheduled: Monthly at 2:00 AM on 1st")

        # Network Hospital Updates - Quarterly (1st of Jan/Apr/Jul/Oct at 3 AM)
        # Note: schedule library doesn't support quarterly directly, so we check manually
        schedule.every().day.at("03:00").do(self.run_network_hospital_update_if_quarterly)
        logger.info("✅ Network hospital update scheduled: Quarterly at 3:00 AM")

        # Full Refresh - Annually (January 1st at 1 AM)
        schedule.every().year.at("01:00").do(self.run_full_refresh)
        logger.info("✅ Full refresh scheduled: Annually on Jan 1st at 1:00 AM")

        # Daily health check (check if pipeline is working)
        schedule.every().day.at("00:00").do(self.health_check)
        logger.info("✅ Health check scheduled: Daily at midnight")

    def run_network_hospital_update_if_quarterly(self):
        """Run network hospital update only on quarterly months"""
        current_month = datetime.now().month
        current_day = datetime.now().day

        # Run on 1st of Jan (1), Apr (4), Jul (7), Oct (10)
        if current_month in [1, 4, 7, 10] and current_day == 1:
            self.run_network_hospital_update()

    def health_check(self):
        """Daily health check"""
        logger.info("Running daily health check...")

        # Check if logs are being written
        log_file = Path("logs/orchestrator.log")
        if log_file.exists():
            size = log_file.stat().st_size
            logger.info(f"Orchestrator log size: {size} bytes")

        # Check if database is accessible
        try:
            orchestrator = PipelineOrchestrator(db_path=self.db_path, dry_run=True)
            policies = orchestrator.get_policy_list()
            logger.info(f"Database health check: {len(policies)} policies found")

        except Exception as e:
            logger.error(f"Database health check failed: {str(e)}")
            self.send_alert(f"Database Health Check Failed: {str(e)}")

    def run(self):
        """Start the scheduler"""
        logger.info("="*60)
        logger.info("Insurance Policy Web Scraping Scheduler")
        logger.info(f"Started at: {datetime.now()}")
        logger.info(f"Database: {self.db_path}")
        logger.info("="*60)

        # Setup schedules
        self.setup_schedules()

        logger.info("\nScheduler is now running. Press Ctrl+C to stop.")
        logger.info("-"*60)

        # Run scheduler loop
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute

        except KeyboardInterrupt:
            logger.info("\nScheduler stopped by user")

        except Exception as e:
            logger.error(f"Scheduler crashed: {str(e)}", exc_info=True)
            raise


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Automated Scheduler for Insurance Policy Scraping')

    parser.add_argument(
        '--db-path',
        default='../policies.db',
        help='Path to SQLite database'
    )

    parser.add_argument(
        '--test-job',
        choices=['csr', 'network', 'full', 'health'],
        help='Run a specific job immediately for testing'
    )

    args = parser.parse_args()

    scheduler = JobScheduler(db_path=args.db_path)

    # If test job specified, run it immediately
    if args.test_job:
        logger.info(f"Running test job: {args.test_job}")

        if args.test_job == 'csr':
            scheduler.run_csr_update()
        elif args.test_job == 'network':
            scheduler.run_network_hospital_update()
        elif args.test_job == 'full':
            scheduler.run_full_refresh()
        elif args.test_job == 'health':
            scheduler.health_check()

        return

    # Otherwise, start scheduler
    scheduler.run()


if __name__ == "__main__":
    main()
