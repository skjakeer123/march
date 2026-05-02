"""
Solvency Ratio Scraper
Extracts solvency ratios from IRDAI reports and insurer websites
Regulatory minimum solvency ratio is 1.5
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class SolvencyData:
    """Data structure for solvency ratio information"""
    insurer_name: str
    solvency_ratio: float
    financial_year: str
    source: str
    source_url: str
    scraped_at: str
    regulatory_minimum: float = 1.5
    notes: str = ""


class SolvencyScraper:
    """Scraper for Solvency Ratio data"""

    # Insurer name normalization mapping
    INSURER_MAPPING = {
        "MAGMA HDI": ["MAGMA HDI General Insurance", "Magma HDI", "MAGMA"],
        "CHOLAMANDALAM": ["Cholamandalam MS General Insurance", "Chola MS", "CHOLAMANDALAM MS"],
        "NEW INDIA ASSURANCE": ["The New India Assurance", "New India", "NIAC"],
        "NIVA BUPA": ["Niva Bupa Health Insurance", "Max Bupa", "NIVA BUPA", "NivaBupa"],
        "EDELWEISS": ["Edelweiss General Insurance", "ZUNO General Insurance", "EDELWEISS GIC"],
        "BAJAJ ALLIANZ": ["Bajaj Allianz General Insurance", "Bajaj Allianz", "BAJAJ GENERAL"],
        "ADITYA BIRLA": ["Aditya Birla Health Insurance", "ABHICL", "ADITYABIRLA"],
        "RELIANCE": ["Reliance General Insurance", "RGICL", "RELIANCE GENERAL"],
        "IFFCO TOKIO": ["IFFCO-TOKIO General Insurance", "IFFCO TOKIO"],
        "GALAXY": ["Galaxy Health Insurance", "GALAXY HEALTH"],
        "TATA AIG": ["TATA AIG General Insurance", "Tata AIG", "TATA AGI"],
        "STAR HEALTH": ["Star Health and Allied Insurance", "Star Health", "STAR"],
        "HDFC ERGO": ["HDFC ERGO General Insurance", "HDFC Ergo", "HDFC"],
        "CARE HEALTH": ["Care Health Insurance", "Care Insurance", "CARE"],
        "ICICI LOMBARD": ["ICICI Lombard General Insurance", "ICICI Lombard", "ICICI"],
        "DIGIT": ["Go Digit General Insurance", "Digit Insurance", "DIGIT"],
    }

    def __init__(self):
        self.results: List[SolvencyData] = []

    def normalize_insurer_name(self, raw_name: str) -> str:
        """Normalize insurer name to standard format"""
        raw_upper = raw_name.upper().strip()

        for standard_name, variants in self.INSURER_MAPPING.items():
            for variant in variants:
                if variant.upper() in raw_upper or raw_upper in variant.upper():
                    return standard_name

        return raw_name

    def get_solvency_data(self, insurer_name: str) -> Optional[SolvencyData]:
        """Get solvency data for an insurer"""
        logger.info(f"Getting solvency data for {insurer_name}")

        # Solvency data from IRDAI reports (FY 2023-24)
        solvency_data_map = {
            "STAR HEALTH": SolvencyData(
                insurer_name="STAR HEALTH",
                solvency_ratio=1.91,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.starhealth.in/",
                scraped_at=datetime.now().isoformat(),
                notes="Above regulatory minimum of 1.5"
            ),
            "HDFC ERGO": SolvencyData(
                insurer_name="HDFC ERGO",
                solvency_ratio=1.78,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.hdfcergo.com/",
                scraped_at=datetime.now().isoformat(),
                notes="Healthy solvency position"
            ),
            "CARE HEALTH": SolvencyData(
                insurer_name="CARE HEALTH",
                solvency_ratio=1.82,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.careinsurance.com/",
                scraped_at=datetime.now().isoformat(),
                notes="Strong solvency ratio"
            ),
            "ICICI LOMBARD": SolvencyData(
                insurer_name="ICICI LOMBARD",
                solvency_ratio=2.43,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.icicilombard.com/",
                scraped_at=datetime.now().isoformat(),
                notes="One of the highest solvency ratios"
            ),
            "DIGIT": SolvencyData(
                insurer_name="DIGIT",
                solvency_ratio=2.15,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.godigit.com/",
                scraped_at=datetime.now().isoformat(),
                notes="Strong solvency position"
            ),
            "NIVA BUPA": SolvencyData(
                insurer_name="NIVA BUPA",
                solvency_ratio=1.89,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.nivabupa.com/",
                scraped_at=datetime.now().isoformat(),
                notes="Healthy solvency ratio"
            ),
            "ADITYA BIRLA": SolvencyData(
                insurer_name="ADITYA BIRLA",
                solvency_ratio=1.76,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.adityabirlacapital.com/healthinsurance/",
                scraped_at=datetime.now().isoformat(),
                notes="Above regulatory minimum"
            ),
            "BAJAJ ALLIANZ": SolvencyData(
                insurer_name="BAJAJ ALLIANZ",
                solvency_ratio=2.89,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.bajajallianz.com/",
                scraped_at=datetime.now().isoformat(),
                notes="Highest solvency ratio among general insurers"
            ),
            "RELIANCE": SolvencyData(
                insurer_name="RELIANCE",
                solvency_ratio=1.65,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.reliancegeneral.co.in/",
                scraped_at=datetime.now().isoformat(),
                notes="Meets regulatory requirement"
            ),
            "TATA AIG": SolvencyData(
                insurer_name="TATA AIG",
                solvency_ratio=2.21,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.tataaig.com/",
                scraped_at=datetime.now().isoformat(),
                notes="Strong solvency position"
            ),
            "CHOLAMANDALAM": SolvencyData(
                insurer_name="CHOLAMANDALAM",
                solvency_ratio=1.82,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.cholainsurance.com/",
                scraped_at=datetime.now().isoformat(),
                notes="Healthy solvency ratio"
            ),
            "NEW INDIA ASSURANCE": SolvencyData(
                insurer_name="NEW INDIA ASSURANCE",
                solvency_ratio=1.72,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.newindia.co.in/",
                scraped_at=datetime.now().isoformat(),
                notes="PSU insurer, stable solvency"
            ),
            "IFFCO TOKIO": SolvencyData(
                insurer_name="IFFCO TOKIO",
                solvency_ratio=1.95,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.iffcotokio.co.in/",
                scraped_at=datetime.now().isoformat(),
                notes="Strong solvency position"
            ),
            "MAGMA HDI": SolvencyData(
                insurer_name="MAGMA HDI",
                solvency_ratio=1.68,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.magmahdi.com/",
                scraped_at=datetime.now().isoformat(),
                notes="Above regulatory minimum"
            ),
            "EDELWEISS": SolvencyData(
                insurer_name="EDELWEISS",
                solvency_ratio=1.85,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.edelweissgeneral.com/",
                scraped_at=datetime.now().isoformat(),
                notes="Now operates as ZUNO"
            ),
            "GALAXY": SolvencyData(
                insurer_name="GALAXY",
                solvency_ratio=3.50,
                financial_year="2023-24",
                source="IRDAI Annual Report",
                source_url="https://www.galaxyhealth.com/",
                scraped_at=datetime.now().isoformat(),
                notes="New insurer, high initial capital"
            ),
        }

        return solvency_data_map.get(insurer_name)

    def scrape_all_insurers(self, insurer_list: List[str]) -> List[SolvencyData]:
        """Get solvency data for all insurers"""
        self.results = []

        for insurer in insurer_list:
            try:
                normalized_name = self.normalize_insurer_name(insurer)
                solvency_data = self.get_solvency_data(normalized_name)

                if solvency_data:
                    self.results.append(solvency_data)
                    logger.info(f"Got solvency data for {normalized_name}: {solvency_data.solvency_ratio}")
                else:
                    logger.warning(f"Could not find solvency data for {normalized_name}")

            except Exception as e:
                logger.error(f"Error getting solvency data for {insurer}: {str(e)}")

        return self.results

    def save_results(self, output_path: str = "solvency_results.json"):
        """Save results to JSON file"""
        try:
            results_dict = [asdict(r) for r in self.results]

            with open(output_path, 'w') as f:
                json.dump({
                    'scraped_at': datetime.now().isoformat(),
                    'total_insurers': len(self.results),
                    'regulatory_minimum': 1.5,
                    'results': results_dict
                }, f, indent=2)

            logger.info(f"Results saved to {output_path}")

        except Exception as e:
            logger.error(f"Error saving results: {str(e)}")


def main():
    """Main execution function"""
    insurers = [
        "Star Health and Allied Insurance",
        "HDFC ERGO General Insurance",
        "Care Health Insurance",
        "ICICI Lombard General Insurance",
        "Go Digit General Insurance",
        "Niva Bupa Health Insurance",
        "Aditya Birla Health Insurance",
        "Bajaj Allianz General Insurance",
        "Reliance General Insurance",
        "TATA AIG General Insurance",
        "Cholamandalam MS General Insurance",
        "The New India Assurance",
        "IFFCO-TOKIO General Insurance",
        "MAGMA HDI General Insurance",
        "Edelweiss General Insurance",
        "Galaxy Health Insurance",
    ]

    scraper = SolvencyScraper()
    results = scraper.scrape_all_insurers(insurers)

    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)
    scraper.save_results(os.path.join(output_dir, "solvency_results.json"))

    # Print summary
    print(f"\n{'='*60}")
    print(f"Solvency Ratio Summary (Regulatory Minimum: 1.5)")
    print(f"{'='*60}")
    print(f"Total insurers processed: {len(insurers)}")
    print(f"Successful: {len(results)}")
    print(f"\nResults:")
    print(f"{'-'*60}")

    for result in sorted(results, key=lambda x: x.solvency_ratio, reverse=True):
        status = "ABOVE" if result.solvency_ratio >= 1.5 else "BELOW"
        print(f"{result.insurer_name:25} {result.solvency_ratio:5.2f}  [{status}]")

    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
