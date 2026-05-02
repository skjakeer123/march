# Insurance Policy Web Scraping Pipeline

## Overview

This pipeline automatically extracts insurance policy features from web sources instead of relying on policy document parsing. It ensures data freshness and accuracy by scraping from authoritative sources.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   ORCHESTRATOR                               │
│  (Scheduler + Coordinator + Validation)                      │
└─────────────────────────────────────────────────────────────┘
                            │
                            ├─────────────┬──────────────┬────────────────┐
                            ▼             ▼              ▼                ▼
                    ┌──────────────┐ ┌─────────┐ ┌──────────────┐ ┌──────────┐
                    │ CSR Scraper  │ │ Network │ │   Features   │ │  IRDAI   │
                    │  (IRDAI)     │ │ Scraper │ │   Scraper    │ │  API     │
                    └──────────────┘ └─────────┘ └──────────────┘ └──────────┘
                            │             │              │                │
                            └─────────────┴──────────────┴────────────────┘
                                            ▼
                                  ┌──────────────────┐
                                  │   Data Merger    │
                                  │   & Validator    │
                                  └──────────────────┘
                                            ▼
                                  ┌──────────────────┐
                                  │  Database Update │
                                  │   (policies.db)  │
                                  └──────────────────┘
```

## Components

### 1. CSR Scraper (`scrapers/csr_scraper.py`)
- **Source**: IRDAI annual reports and public disclosures
- **Frequency**: Monthly
- **Data Extracted**: Claim Settlement Ratio for each insurer
- **Output**: JSON with insurer_name → CSR mapping

### 2. Network Hospital Scraper (`scrapers/network_hospital_scraper.py`)
- **Sources**:
  - Official insurer websites
  - Insurance aggregator sites (PolicyBazaar, PolicyX, etc.)
- **Frequency**: Quarterly
- **Data Extracted**: Network hospital count for each insurer
- **Output**: JSON with insurer_name → hospital_count mapping

### 3. Policy Features Scraper (`scrapers/policy_features_scraper.py`)
- **Sources**:
  - PolicyBazaar, PolicyX, Beshak.org
  - Official insurer product pages
- **Frequency**: Quarterly
- **Data Extracted**:
  - Room rent limits
  - Copayment details
  - Restoration benefits
  - Waiting periods
  - No Claim Bonus
  - Maternity coverage
  - Pre/post hospitalization coverage
- **Output**: JSON with detailed feature data per policy

### 4. IRDAI API Client (`scrapers/irdai_api.py`)
- **Purpose**: Fetch structured data directly from IRDAI if API available
- **Fallback**: Web scraping if API unavailable

### 5. Orchestrator (`orchestrator.py`)
- **Responsibilities**:
  - Schedule scraping jobs
  - Coordinate multiple scrapers
  - Merge data from multiple sources
  - Validate data quality
  - Update database
  - Log errors and send alerts

### 6. Data Validator (`validators/data_validator.py`)
- **Validation Rules**:
  - CSR must be between 0-100%
  - Network hospitals must be > 0
  - Detect anomalous changes (>20% difference from previous value)
  - Flag missing or null values
  - Cross-reference data from multiple sources

## Data Sources Priority

### Primary Sources (Highest Trust)
1. IRDAI official reports
2. Official insurer websites
3. IRDAI public disclosure documents

### Secondary Sources (Verification)
1. PolicyBazaar
2. PolicyX
3. Beshak.org
4. RenewBuy

### Tertiary Sources (Additional Context)
1. Insurance aggregator blogs
2. News articles
3. Social media (for updates)

## Scraping Strategy

### MCP Tools Integration
The pipeline leverages Firecrawl MCP for robust web scraping:

```python
# Use Firecrawl MCP for JavaScript-heavy sites
from mcp_firecrawl import FirecrawlClient

client = FirecrawlClient()
result = client.scrape_url(
    url="https://www.policybazaar.com/...",
    formats=["markdown", "html"],
    wait_for_selector=".claim-settlement-ratio"
)
```

### Fallback Strategy
1. Try Firecrawl MCP (handles JavaScript, dynamic content)
2. Fallback to standard requests + BeautifulSoup
3. Fallback to Selenium/Playwright for complex sites
4. Manual review queue for failed scrapes

## Database Schema Updates

### New Fields Added
- `last_scraped_at`: Timestamp of last successful scrape
- `data_source`: Source of the data (e.g., "IRDAI", "PolicyBazaar")
- `confidence_score`: 0.0-1.0 confidence in data accuracy
- `needs_review`: Boolean flag for manual review

### Audit Trail
- `policy_data_audit` table tracks all changes
- Stores old_value, new_value, changed_at, source

## Scheduling

### Cron Schedule
```
# CSR updates - Monthly (1st of each month)
0 0 1 * * python orchestrator.py --job csr_update

# Network hospitals - Quarterly (1st day of Jan, Apr, Jul, Oct)
0 0 1 1,4,7,10 * python orchestrator.py --job network_update

# Policy features - Quarterly
0 0 1 1,4,7,10 * python orchestrator.py --job features_update

# Full refresh - Annually (January 1st)
0 0 1 1 * python orchestrator.py --job full_refresh
```

## Error Handling

### Retry Logic
- 3 retries with exponential backoff
- 5, 10, 20 second delays
- Log failures to `scraping_errors.log`

### Alerts
- Email alerts for critical failures
- Slack notifications for data quality issues
- Dashboard for monitoring scraping health

## Data Quality Metrics

### Tracked Metrics
- Scraping success rate
- Data freshness (days since last update)
- Data completeness (% fields populated)
- Cross-source consistency (agreement between sources)
- Change detection (flag significant changes)

### Quality Thresholds
- Success rate < 80% → Alert
- Data age > 90 days → Warning
- Completeness < 70% → Review required
- Cross-source disagreement > 15% → Flag for manual check

## Setup Instructions

### Prerequisites
```bash
pip install -r requirements.txt
```

### Configuration
Create `.env` file:
```env
# Database
DATABASE_PATH=/path/to/policies.db

# MCP Tools
FIRECRAWL_API_KEY=your_api_key

# Alerts
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
ALERT_EMAIL=admin@example.com

# Logging
LOG_LEVEL=INFO
LOG_PATH=/var/log/insurance_scraper/
```

### Running the Pipeline

#### Manual Run
```bash
# Run specific scraper
python scrapers/csr_scraper.py

# Run full pipeline
python orchestrator.py --job full_refresh

# Dry run (no database updates)
python orchestrator.py --job full_refresh --dry-run
```

#### Automated (Production)
```bash
# Install systemd service
sudo cp systemd/insurance-scraper.service /etc/systemd/system/
sudo systemctl enable insurance-scraper.service
sudo systemctl start insurance-scraper.service

# Setup cron jobs
crontab -e
# Add jobs from scheduling section above
```

## Monitoring & Debugging

### Logs
- `logs/scraper.log`: All scraping activity
- `logs/errors.log`: Error details
- `logs/data_changes.log`: All database updates

### Dashboard
Access monitoring dashboard at: `http://localhost:8080/scraper-dashboard`

### CLI Tools
```bash
# Check pipeline status
python cli.py status

# View recent scraping results
python cli.py results --last 7d

# Force update specific policy
python cli.py update --policy-id MAGHLIP20101V021920_ONEHEALTH

# Validate data quality
python cli.py validate --threshold 0.8
```

## Testing

### Unit Tests
```bash
pytest tests/unit/
```

### Integration Tests
```bash
pytest tests/integration/
```

### End-to-End Tests
```bash
pytest tests/e2e/
```

## Maintenance

### Weekly
- Review scraping error logs
- Check data quality metrics
- Verify alert system functioning

### Monthly
- Update scraper selectors if websites changed
- Review and update data source priorities
- Analyze CSR trends and anomalies

### Quarterly
- Performance optimization
- Add new data sources
- Update validation rules

### Annually
- Full pipeline audit
- Technology stack review
- Scraping strategy refinement

## Future Enhancements

### Phase 2
- [ ] Real-time policy updates via webhooks
- [ ] ML-based data validation
- [ ] Automated selector discovery
- [ ] Multi-language support

### Phase 3
- [ ] Blockchain-based data provenance
- [ ] Federated learning for policy comparison
- [ ] API for external consumers
- [ ] Mobile app integration

## Contributing

See `CONTRIBUTING.md` for development guidelines.

## License

Internal use only. Do not distribute.
