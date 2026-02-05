# Federal Data Scraper

A Python toolkit for scraping, extracting, and processing federal government datasets. Supports Bureau of Labor Statistics (BLS), Centers for Disease Control (CDC), and other federal data sources.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![BLS](https://img.shields.io/badge/BLS-API-green.svg)
![CDC](https://img.shields.io/badge/CDC-WONDER-orange.svg)

## Features

- **BLS Data Extraction**: Unemployment, CPI, employment statistics via API
- **CDC WONDER**: Mortality, disease incidence, health statistics
- **EPA AQS**: Air quality monitoring data
- **Data.gov Integration**: Access to 200,000+ federal datasets
- **Automated Updates**: Schedule regular data refreshes
- **Data Validation**: Built-in quality checks and schema validation

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

### Bureau of Labor Statistics (BLS)

```python
from federal_scraper import BLSScraper

bls = BLSScraper(api_key="YOUR_BLS_API_KEY")

# Get unemployment rates by state
unemployment = bls.get_unemployment(
    geography="state",
    start_year=2019,
    end_year=2024
)

# Get Consumer Price Index
cpi = bls.get_cpi(
    start_year=2020,
    end_year=2024,
    seasonally_adjusted=True
)

# Get employment by industry
employment = bls.get_employment_by_industry(
    industry="manufacturing",
    geography="national"
)
```

### Centers for Disease Control (CDC)

```python
from federal_scraper import CDCScraper

cdc = CDCScraper()

# Get mortality data by state
mortality = cdc.get_mortality(
    cause="all",
    geography="state",
    year_range=(2018, 2022)
)

# Get COVID-19 data
covid = cdc.get_covid_data(
    geography="county",
    metrics=["cases", "deaths", "vaccinations"]
)

# Get chronic disease indicators
chronic = cdc.get_chronic_disease_indicators(
    conditions=["diabetes", "obesity", "heart_disease"],
    geography="state"
)
```

### EPA Air Quality

```python
from federal_scraper import EPAScraper

epa = EPAScraper(api_key="YOUR_EPA_API_KEY")

# Get PM2.5 measurements
pm25 = epa.get_air_quality(
    parameter="PM2.5",
    state="39",  # Ohio
    start_date="2023-01-01",
    end_date="2023-12-31"
)
```

## Supported Data Sources

| Source | Data Types | API Required |
|--------|-----------|--------------|
| BLS | Employment, CPI, Wages | Yes (free) |
| CDC WONDER | Mortality, Disease | No |
| EPA AQS | Air Quality | Yes (free) |
| Census | Demographics | Yes (free) |
| Data.gov | 200k+ datasets | Varies |

## Project Structure

```
federal-data-scraper/
├── src/
│   ├── bls_scraper.py      # Bureau of Labor Statistics
│   ├── cdc_scraper.py      # CDC WONDER and other health data
│   ├── epa_scraper.py      # EPA Air Quality System
│   ├── datagov_client.py   # Data.gov CKAN API
│   ├── utils.py            # Common utilities
│   └── validators.py       # Data validation
├── examples/
│   ├── unemployment_analysis.py
│   ├── health_indicators.py
│   └── air_quality_monitoring.py
├── tests/
├── config.yaml
├── requirements.txt
└── README.md
```

## Example: Multi-Source Analysis

```python
from federal_scraper import BLSScraper, CDCScraper
import pandas as pd

# Initialize scrapers
bls = BLSScraper()
cdc = CDCScraper()

# Get unemployment by state
unemployment = bls.get_unemployment(geography="state", start_year=2022)

# Get health indicators by state
health = cdc.get_chronic_disease_indicators(
    conditions=["diabetes", "obesity"],
    geography="state"
)

# Merge datasets
combined = unemployment.merge(health, on="state_fips")

# Analyze correlation
correlation = combined["unemployment_rate"].corr(combined["diabetes_rate"])
print(f"Unemployment-Diabetes correlation: {correlation:.3f}")
```

## Configuration

Create a `config.yaml` file:

```yaml
bls:
  api_key: ${BLS_API_KEY}
  rate_limit: 500  # requests per day without key

cdc:
  wonder_url: https://wonder.cdc.gov
  timeout: 60

epa:
  api_key: ${EPA_API_KEY}
  base_url: https://aqs.epa.gov/data/api

cache:
  enabled: true
  directory: .cache
  ttl_hours: 24
```

## Data Validation

```python
from federal_scraper.validators import DataValidator

validator = DataValidator()

# Validate BLS data structure
is_valid = validator.validate_bls_response(data)

# Check for missing values
quality_report = validator.check_data_quality(df)
print(quality_report)
```

## Scheduling Updates

```python
from federal_scraper import DataScheduler

scheduler = DataScheduler()

# Schedule weekly BLS update
scheduler.add_job(
    name="weekly_unemployment",
    scraper="bls",
    function="get_unemployment",
    schedule="0 9 * * MON",  # Every Monday at 9 AM
    output_path="data/unemployment_weekly.csv"
)

# Run scheduler
scheduler.run()
```

## License

MIT License

## Author

Mir Md Tasnim Alam  
[GitHub](https://github.com/tasnim966937) | [ORCID](https://orcid.org/0009-0003-3619-6367)
