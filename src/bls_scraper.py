"""
BLS Scraper - Bureau of Labor Statistics data extraction.

Author: Mir Md Tasnim Alam
"""

import os
import logging
import time
from typing import Dict, List, Optional, Union
from datetime import datetime

import requests
import pandas as pd

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BLSScraper:
    """
    Bureau of Labor Statistics data scraper.
    
    Extracts data from BLS Public Data API v2:
    - Unemployment statistics (LAUS)
    - Consumer Price Index (CPI)
    - Employment by industry (CES)
    - Wages and earnings
    - Producer Price Index (PPI)
    
    API Documentation: https://www.bls.gov/developers/
    """
    
    BASE_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
    
    # Series ID prefixes
    SERIES_PREFIXES = {
        "unemployment_rate": "LASST",  # Local Area Unemployment Statistics
        "unemployment_national": "LNS14000000",
        "cpi_all_urban": "CUUR0000SA0",  # CPI-U All Items
        "cpi_core": "CUUR0000SA0L1E",  # CPI-U Less Food and Energy
        "employment_national": "CES0000000001",  # Total Nonfarm
    }
    
    # State FIPS to BLS area codes
    STATE_AREA_CODES = {
        "01": "01", "02": "02", "04": "04", "05": "05", "06": "06",
        "08": "08", "09": "09", "10": "10", "11": "11", "12": "12",
        "13": "13", "15": "15", "16": "16", "17": "17", "18": "18",
        "19": "19", "20": "20", "21": "21", "22": "22", "23": "23",
        "24": "24", "25": "25", "26": "26", "27": "27", "28": "28",
        "29": "29", "30": "30", "31": "31", "32": "32", "33": "33",
        "34": "34", "35": "35", "36": "36", "37": "37", "38": "38",
        "39": "39", "40": "40", "41": "41", "42": "42", "44": "44",
        "45": "45", "46": "46", "47": "47", "48": "48", "49": "49",
        "50": "50", "51": "51", "53": "53", "54": "54", "55": "55",
        "56": "56", "72": "72"
    }
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize BLS scraper.
        
        Args:
            api_key: BLS API key. Get one at https://data.bls.gov/registrationEngine/
                    Without key: 25 series, 10 years max
                    With key: 50 series, 20 years max
        """
        self.api_key = api_key or os.environ.get("BLS_API_KEY")
        self.session = requests.Session()
        
        # Rate limiting
        self._last_request_time = 0
        self._rate_limit_delay = 0.5 if self.api_key else 2.0
        
        logger.info(f"BLS Scraper initialized (API key: {'Yes' if self.api_key else 'No'})")
    
    def get_unemployment(
        self,
        geography: str = "national",
        states: Optional[List[str]] = None,
        start_year: int = 2020,
        end_year: Optional[int] = None,
        seasonally_adjusted: bool = True
    ) -> pd.DataFrame:
        """
        Get unemployment rate data.
        
        Args:
            geography: 'national', 'state', or 'metro'
            states: List of state FIPS codes (for state geography)
            start_year: Start year
            end_year: End year (default: current year)
            seasonally_adjusted: Use seasonally adjusted data
            
        Returns:
            DataFrame with unemployment data
        """
        end_year = end_year or datetime.now().year
        
        logger.info(f"Fetching unemployment data: {geography}, {start_year}-{end_year}")
        
        if geography == "national":
            series_ids = [self.SERIES_PREFIXES["unemployment_national"]]
        elif geography == "state":
            states = states or list(self.STATE_AREA_CODES.keys())
            # Build series IDs for each state
            # Format: LASST{state}0000000000003 for unemployment rate
            adj = "S" if seasonally_adjusted else "U"
            series_ids = [
                f"LA{adj}ST{state}0000000000003"
                for state in states
            ]
        else:
            raise ValueError(f"Unsupported geography: {geography}")
        
        # Fetch data (BLS API limits to 50 series per request)
        all_data = []
        for i in range(0, len(series_ids), 50):
            batch = series_ids[i:i+50]
            data = self._fetch_series(batch, start_year, end_year)
            all_data.extend(data)
        
        # Convert to DataFrame
        df = self._parse_series_data(all_data)
        
        # Add geography info for state data
        if geography == "state":
            df["state_fips"] = df["series_id"].str[5:7]
        
        df["metric"] = "unemployment_rate"
        
        return df
    
    def get_cpi(
        self,
        start_year: int = 2020,
        end_year: Optional[int] = None,
        seasonally_adjusted: bool = True,
        item: str = "all"
    ) -> pd.DataFrame:
        """
        Get Consumer Price Index data.
        
        Args:
            start_year: Start year
            end_year: End year (default: current year)
            seasonally_adjusted: Use seasonally adjusted data
            item: 'all' for all items, 'core' for less food/energy
            
        Returns:
            DataFrame with CPI data
        """
        end_year = end_year or datetime.now().year
        
        logger.info(f"Fetching CPI data: {start_year}-{end_year}")
        
        # Select series based on item type
        adj = "S" if seasonally_adjusted else "U"
        
        if item == "all":
            series_id = f"CU{adj}R0000SA0"
        elif item == "core":
            series_id = f"CU{adj}R0000SA0L1E"
        else:
            raise ValueError(f"Unknown CPI item type: {item}")
        
        data = self._fetch_series([series_id], start_year, end_year)
        df = self._parse_series_data(data)
        
        df["metric"] = f"cpi_{item}"
        df["seasonally_adjusted"] = seasonally_adjusted
        
        return df
    
    def get_employment_by_industry(
        self,
        industry: str = "total",
        geography: str = "national",
        start_year: int = 2020,
        end_year: Optional[int] = None
    ) -> pd.DataFrame:
        """
        Get employment data by industry.
        
        Args:
            industry: Industry code or name ('total', 'manufacturing', 'healthcare', etc.)
            geography: 'national' or 'state'
            start_year: Start year
            end_year: End year
            
        Returns:
            DataFrame with employment data
        """
        end_year = end_year or datetime.now().year
        
        # Industry codes (NAICS-based)
        industry_codes = {
            "total": "00000000",
            "manufacturing": "30000000",
            "healthcare": "65620000",
            "retail": "42000000",
            "construction": "20000000",
            "finance": "55000000",
            "information": "50000000",
            "education": "65610000"
        }
        
        code = industry_codes.get(industry.lower())
        if not code:
            raise ValueError(f"Unknown industry: {industry}. Valid: {list(industry_codes.keys())}")
        
        # Current Employment Statistics (CES) series
        # Format: CES{adjustment}{supersector}{industry}{data_type}
        series_id = f"CES{code}01"  # 01 = All Employees, Thousands
        
        data = self._fetch_series([series_id], start_year, end_year)
        df = self._parse_series_data(data)
        
        df["industry"] = industry
        df["metric"] = "employment_thousands"
        
        return df
    
    def get_average_hourly_earnings(
        self,
        industry: str = "total",
        start_year: int = 2020,
        end_year: Optional[int] = None
    ) -> pd.DataFrame:
        """
        Get average hourly earnings data.
        
        Args:
            industry: Industry ('total', 'manufacturing', etc.)
            start_year: Start year
            end_year: End year
            
        Returns:
            DataFrame with earnings data
        """
        end_year = end_year or datetime.now().year
        
        industry_codes = {
            "total": "05000000",
            "manufacturing": "30000000",
            "construction": "20000000"
        }
        
        code = industry_codes.get(industry.lower(), "05000000")
        
        # Average hourly earnings data type = 03
        series_id = f"CES{code}03"
        
        data = self._fetch_series([series_id], start_year, end_year)
        df = self._parse_series_data(data)
        
        df["industry"] = industry
        df["metric"] = "avg_hourly_earnings"
        
        return df
    
    def search_series(self, keyword: str) -> pd.DataFrame:
        """
        Search for BLS series by keyword.
        
        Note: This uses BLS series catalog which may have limited search.
        """
        # This would typically use the BLS series catalog
        # For now, return common series
        common_series = [
            {"series_id": "LNS14000000", "title": "Unemployment Rate", "survey": "CPS"},
            {"series_id": "CUUR0000SA0", "title": "CPI-U All Items", "survey": "CPI"},
            {"series_id": "CES0000000001", "title": "Total Nonfarm Employment", "survey": "CES"},
        ]
        
        df = pd.DataFrame(common_series)
        keyword_lower = keyword.lower()
        
        return df[
            df["title"].str.lower().str.contains(keyword_lower) |
            df["survey"].str.lower().str.contains(keyword_lower)
        ]
    
    def _fetch_series(
        self,
        series_ids: List[str],
        start_year: int,
        end_year: int
    ) -> List[Dict]:
        """Fetch data for multiple series from BLS API."""
        self._apply_rate_limit()
        
        payload = {
            "seriesid": series_ids,
            "startyear": str(start_year),
            "endyear": str(end_year)
        }
        
        if self.api_key:
            payload["registrationkey"] = self.api_key
        
        headers = {"Content-type": "application/json"}
        
        response = self.session.post(
            self.BASE_URL,
            json=payload,
            headers=headers,
            timeout=30
        )
        response.raise_for_status()
        
        result = response.json()
        
        if result["status"] != "REQUEST_SUCCEEDED":
            raise ValueError(f"BLS API error: {result.get('message', 'Unknown error')}")
        
        return result.get("Results", {}).get("series", [])
    
    def _parse_series_data(self, series_list: List[Dict]) -> pd.DataFrame:
        """Parse BLS API response into DataFrame."""
        records = []
        
        for series in series_list:
            series_id = series["seriesID"]
            
            for item in series.get("data", []):
                record = {
                    "series_id": series_id,
                    "year": int(item["year"]),
                    "period": item["period"],
                    "period_name": item.get("periodName", ""),
                    "value": float(item["value"]) if item["value"] != "-" else None,
                    "footnotes": item.get("footnotes", [])
                }
                
                # Parse period to get month
                if item["period"].startswith("M"):
                    record["month"] = int(item["period"][1:])
                    record["date"] = f"{item['year']}-{record['month']:02d}-01"
                
                records.append(record)
        
        df = pd.DataFrame(records)
        
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
        
        return df
    
    def _apply_rate_limit(self) -> None:
        """Apply rate limiting between requests."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self._rate_limit_delay:
            time.sleep(self._rate_limit_delay - elapsed)
        self._last_request_time = time.time()


def get_bls_api_key() -> None:
    """Print instructions for getting BLS API key."""
    print("""
    To get a BLS API key (free):
    1. Go to https://data.bls.gov/registrationEngine/
    2. Register with your email
    3. Set environment variable: export BLS_API_KEY=your_key
    
    Benefits of API key:
    - 50 series per query (vs 25)
    - 20 years of data (vs 10)
    - Higher rate limits
    """)
