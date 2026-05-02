"""
Policy Web Scraper for Insurance Aggregator Sites
Scrapes PolicyBazaar, PolicyX, InsuranceDekho, Coverfox, Turtlemint, etc.
to fill missing Q&A answers
"""
import os
import sys
import json
import time
import re
from pathlib import Path
from typing import Dict, List, Any, Optional
from urllib.parse import quote_plus
import requests
from bs4 import BeautifulSoup

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.database import PolicyDatabase


class PolicyAggregatorScraper:
    """Scrapes policy information from multiple aggregator websites"""

    def __init__(self):
        self.db = PolicyDatabase()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })

        # Output directory
        self.base_dir = Path(__file__).parent.parent
        self.scraped_data_dir = self.base_dir / "policy_qa_database" / "scraped_data"
        self.scraped_data_dir.mkdir(exist_ok=True)

        # Aggregator site patterns
        self.aggregators = {
            'policybazaar': 'https://www.policybazaar.com',
            'policyx': 'https://www.policyx.com',
            'insurancedekho': 'https://www.insurancedekho.com',
            'coverfox': 'https://www.coverfox.com',
            'turtlemint': 'https://www.turtlemint.com'
        }

    def normalize_policy_name(self, policy_name: str, provider_name: str) -> Dict[str, str]:
        """Generate search-friendly policy and provider names"""
        # Clean policy name
        policy_clean = policy_name.strip().replace('_', ' ')

        # Clean provider name
        provider_clean = provider_name.strip()
        provider_clean = re.sub(r'\s+(Insurance|General|Health|Company|Ltd\.?|Limited|Private|Pvt\.?).*$', '', provider_clean, flags=re.IGNORECASE)

        return {
            'policy_name': policy_clean,
            'provider_name': provider_clean,
            'search_query': f"{provider_clean} {policy_clean} health insurance"
        }

    def search_google_for_policy_pages(self, policy_name: str, provider_name: str) -> List[Dict[str, str]]:
        """Search Google for policy information pages"""
        normalized = self.normalize_policy_name(policy_name, provider_name)
        search_query = normalized['search_query']

        results = []

        # Search for each aggregator
        for aggregator_name, base_url in self.aggregators.items():
            query = f"{search_query} site:{base_url.replace('https://', '')}"
            print(f"  Searching: {query}")

            try:
                # Note: This is a simplified version. In production, use Google Custom Search API
                # or Serper API for better results
                search_url = f"https://www.google.com/search?q={quote_plus(query)}"

                # For now, we'll construct likely URLs based on patterns
                # Real implementation should use actual Google search results

                if aggregator_name == 'policybazaar':
                    # PolicyBazaar URL pattern
                    provider_slug = provider_name.lower().replace(' ', '-').replace('general', '').strip('-')
                    policy_slug = policy_name.lower().replace(' ', '-')
                    url = f"{base_url}/insurance-companies/{provider_slug}-health-insurance/{policy_slug}/"
                    results.append({
                        'aggregator': aggregator_name,
                        'url': url,
                        'confidence': 'high'
                    })

                elif aggregator_name == 'policyx':
                    provider_slug = provider_name.lower().replace(' ', '-').replace('general', '').replace('insurance', '').strip('-')
                    policy_slug = policy_name.lower().replace(' ', '-')
                    url = f"{base_url}/health-insurance/{provider_slug}-health-insurance/{policy_slug}.php"
                    results.append({
                        'aggregator': aggregator_name,
                        'url': url,
                        'confidence': 'medium'
                    })

                elif aggregator_name == 'insurancedekho':
                    provider_slug = provider_name.lower().replace(' ', '-').replace('general', '').strip('-')
                    policy_slug = policy_name.lower().replace(' ', '-')
                    url = f"{base_url}/health-insurance/{provider_slug}/{policy_slug}"
                    results.append({
                        'aggregator': aggregator_name,
                        'url': url,
                        'confidence': 'medium'
                    })

            except Exception as e:
                print(f"    Error searching {aggregator_name}: {str(e)}")

        return results

    def scrape_policybazaar(self, url: str) -> Dict[str, Any]:
        """Scrape PolicyBazaar policy page"""
        try:
            print(f"    Scraping PolicyBazaar: {url}")
            response = self.session.get(url, timeout=15)

            if response.status_code != 200:
                print(f"    Status code: {response.status_code}")
                return None

            soup = BeautifulSoup(response.content, 'html.parser')

            data = {
                'source': 'policybazaar',
                'url': url,
                'scraped_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                'data': {}
            }

            # Extract sum insured
            sum_insured_section = soup.find(text=re.compile(r'Sum Insured', re.I))
            if sum_insured_section:
                parent = sum_insured_section.find_parent()
                if parent:
                    sum_insured_text = parent.get_text(strip=True)
                    data['data']['sum_insured'] = sum_insured_text

            # Extract key features
            features_section = soup.find_all(['h2', 'h3'], text=re.compile(r'Key Features|Benefits', re.I))
            if features_section:
                for section in features_section:
                    next_list = section.find_next(['ul', 'ol'])
                    if next_list:
                        features = [li.get_text(strip=True) for li in next_list.find_all('li')]
                        data['data']['key_features'] = features

            # Extract coverage details
            coverage_keywords = ['Room Rent', 'Daycare', 'Ambulance', 'Maternity', 'AYUSH', 'OPD',
                                'No Claim Bonus', 'Restoration', 'Health Checkup', 'Waiting Period',
                                'Co-payment', 'Deductible', 'Network Hospitals']

            for keyword in coverage_keywords:
                elements = soup.find_all(text=re.compile(keyword, re.I))
                for elem in elements:
                    parent = elem.find_parent()
                    if parent:
                        text = parent.get_text(strip=True)
                        if len(text) < 500:  # Avoid huge blocks
                            key = keyword.lower().replace(' ', '_')
                            if key not in data['data']:
                                data['data'][key] = []
                            data['data'][key].append(text)

            # Extract main content
            main_content = soup.find(['div', 'section'], class_=re.compile(r'content|description|details', re.I))
            if main_content:
                paragraphs = main_content.find_all('p')
                data['data']['full_description'] = ' '.join([p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)])

            return data if data['data'] else None

        except Exception as e:
            print(f"    Error scraping PolicyBazaar: {str(e)}")
            return None

    def scrape_policyx(self, url: str) -> Dict[str, Any]:
        """Scrape PolicyX policy page"""
        try:
            print(f"    Scraping PolicyX: {url}")
            response = self.session.get(url, timeout=15)

            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.content, 'html.parser')

            data = {
                'source': 'policyx',
                'url': url,
                'scraped_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                'data': {}
            }

            # Extract features table
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        key = cells[0].get_text(strip=True).lower().replace(' ', '_')
                        value = cells[1].get_text(strip=True)
                        if key and value and len(value) < 200:
                            data['data'][key] = value

            # Extract benefits list
            benefits_section = soup.find(['div', 'section'], class_=re.compile(r'benefit|feature', re.I))
            if benefits_section:
                list_items = benefits_section.find_all('li')
                data['data']['benefits'] = [li.get_text(strip=True) for li in list_items]

            return data if data['data'] else None

        except Exception as e:
            print(f"    Error scraping PolicyX: {str(e)}")
            return None

    def scrape_insurancedekho(self, url: str) -> Dict[str, Any]:
        """Scrape InsuranceDekho policy page"""
        try:
            print(f"    Scraping InsuranceDekho: {url}")
            response = self.session.get(url, timeout=15)

            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.content, 'html.parser')

            data = {
                'source': 'insurancedekho',
                'url': url,
                'scraped_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                'data': {}
            }

            # Extract key information
            info_cards = soup.find_all(['div', 'section'], class_=re.compile(r'card|box|feature', re.I))
            for card in info_cards:
                heading = card.find(['h3', 'h4', 'strong'])
                if heading:
                    key = heading.get_text(strip=True).lower().replace(' ', '_')
                    content = card.get_text(strip=True)
                    if content and len(content) < 300:
                        data['data'][key] = content

            return data if data['data'] else None

        except Exception as e:
            print(f"    Error scraping InsuranceDekho: {str(e)}")
            return None

    def scrape_policy(self, policy_id: str, policy_name: str, provider_name: str) -> Dict[str, Any]:
        """Scrape policy information from all available aggregators"""
        print(f"\n{'='*80}")
        print(f"Scraping: {policy_name} by {provider_name}")
        print(f"{'='*80}")

        # Find policy pages
        policy_pages = self.search_google_for_policy_pages(policy_name, provider_name)

        print(f"Found {len(policy_pages)} potential pages")

        scraped_data = {
            'policy_id': policy_id,
            'policy_name': policy_name,
            'provider_name': provider_name,
            'sources': []
        }

        # Try scraping each source
        for page in policy_pages:
            aggregator = page['aggregator']
            url = page['url']

            try:
                if aggregator == 'policybazaar':
                    result = self.scrape_policybazaar(url)
                elif aggregator == 'policyx':
                    result = self.scrape_policyx(url)
                elif aggregator == 'insurancedekho':
                    result = self.scrape_insurancedekho(url)
                else:
                    result = None

                if result:
                    scraped_data['sources'].append(result)
                    print(f"    ✅ Successfully scraped from {aggregator}")

                # Delay between requests
                time.sleep(2)

            except Exception as e:
                print(f"    ❌ Error scraping {aggregator}: {str(e)}")

        # Save scraped data
        if scraped_data['sources']:
            output_file = self.scraped_data_dir / f"{policy_id}_scraped.json"
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(scraped_data, f, indent=2, ensure_ascii=False)

            print(f"\n✅ Saved scraped data to: {output_file}")
            print(f"   Sources: {len(scraped_data['sources'])}")

        return scraped_data

    def scrape_all_policies(self, limit: int = None):
        """Scrape information for all policies"""
        policies = self.db.get_all_policies()

        if limit:
            policies = policies[:limit]

        print(f"\n🚀 Starting web scraping for {len(policies)} policies...")

        for idx, policy in enumerate(policies, 1):
            print(f"\n[{idx}/{len(policies)}] Processing: {policy['plan_name']}")

            self.scrape_policy(
                policy['id'],
                policy['plan_name'],
                policy['provider_name']
            )

            # Delay between policies
            time.sleep(3)

        print(f"\n{'='*80}")
        print(f"✅ COMPLETED: Scraped data for {len(policies)} policies")
        print(f"📁 Output directory: {self.scraped_data_dir}")
        print(f"{'='*80}")


def main():
    """Main entry point"""
    scraper = PolicyAggregatorScraper()

    # Test with 1 policy first
    policy_record = scraper.db.get_policy_by_id("MAGHLIP20101V021920_ONEHEALTH")
    if policy_record:
        scraper.scrape_policy(
            policy_record['id'],
            policy_record['plan_name'],
            policy_record['provider_name']
        )


if __name__ == "__main__":
    main()
