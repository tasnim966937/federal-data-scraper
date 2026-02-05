"""
CDC Scraper - Centers for Disease Control data extraction.

Author: Mir Md Tasnim Alam
"""

import os
import logging
import time
from typing import Dict, List, Optional, Tuple

import requests
import pandas as pd
from io import StringIO

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CDCScraper:
    """
    CDC data scraper for public health datasets.
    
    Data sources:
    - CDC WONDER (Wide-ranging Online Data for Epidemiologic Research)
    - CDC Open Data Portal
    - COVID-19 Data Tracker
    - Chronic Disease Indicators
    
    API Documentation: https://open.cdc.gov/apis.html
    """
    
    WONDER_URL = "https://wonder.cdc.gov"
    OPEN_DATA_URL = "https://data.cdc.gov/resource"
    COVID_URL = "https://data.cdc.gov/resource"
    
    # Common dataset IDs on CDC Open Data Portal
    DATASETS = {
        "covid_cases_deaths": "9mfq-cb36",
        "covid_vaccinations": "8xkx-amqh",
        "chronic_disease": "g4ie-h725",
        "mortality_underlying": "bi63-dtpu",
        "natality": "kf2r-3nxn",
        "diabetes": "f8ti-h92k"
    }
    
    # State FIPS codes
    STATE_FIPS = {
        "Alabama": "01", "Alaska": "02", "Arizona": "04", "Arkansas": "05",
        "California": "06", "Colorado": "08", "Connecticut": "09", "Delaware": "10",
        "Florida": "12", "Georgia": "13", "Hawaii": "15", "Idaho": "16",
        "Illinois": "17", "Indiana": "18", "Iowa": "19", "Kansas": "20",
        "Kentucky": "21", "Louisiana": "22", "Maine": "23", "Maryland": "24",
        "Massachusetts": "25", "Michigan": "26", "Minnesota": "27", "Mississippi": "28",
        "Missouri": "29", "Montana": "30", "Nebraska": "31", "Nevada": "32",
        "New Hampshire": "33", "New Jersey": "34", "New Mexico": "35", "New York": "36",
        "North Carolina": "37", "North Dakota": "38", "Ohio": "39", "Oklahoma": "40",
        "Oregon": "41", "Pennsylvania": "42", "Rhode Island": "44", "South Carolina": "45",
        "South Dakota": "46", "Tennessee": "47", "Texas": "48", "Utah": "49",
        "Vermont": "50", "Virginia": "51", "Washington": "53", "West Virginia": "54",
        "Wisconsin": "55", "Wyoming": "56"
    }
    
    def __init__(self, app_token: Optional[str] = None):
        """
        Initialize CDC scraper.
        
        Args:
            app_token: Socrata app token for higher rate limits.
                      Get one at https://data.cdc.gov/profile/edit/developer_settings
        """
        self.app_token = app_token or os.environ.get("CDC_APP_TOKEN")
        self.session = requests.Session()
        
        if self.app_token:
            self.session.headers["X-App-Token"] = self.app_token
        
        self._last_request_time = 0
        
        logger.info("CDC Scraper initialized")
    
    def get_covid_data(
        self,
        geography: str = "state",
        metrics: List[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        states: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        Get COVID-19 case and death data.
        
        Args:
            geography: 'state' or 'county'
            metrics: List of metrics ['cases', 'deaths', 'vaccinations']
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            states: Filter to specific states
            
        Returns:
            DataFrame with COVID-19 data
        """
        metrics = metrics or ["cases", "deaths"]
        
        logger.info(f"Fetching COVID-19 data: {geography}, metrics={metrics}")
        
        # Use CDC COVID-19 dataset
        dataset_id = self.DATASETS["covid_cases_deaths"]
        
        # Build query
        params = {
            "$limit": 50000,
            "$order": "submission_date DESC"
        }
        
        # Add date filters
        if start_date:
            params["$where"] = f"submission_date >= '{start_date}'"
        if end_date:
            where_clause = params.get("$where", "")
            if where_clause:
                params["$where"] = f"{where_clause} AND submission_date <= '{end_date}'"
            else:
                params["$where"] = f"submission_date <= '{end_date}'"
        
        # Add state filter
        if states:
            state_filter = " OR ".join([f"state='{s}'" for s in states])
            where_clause = params.get("$where", "")
            if where_clause:
                params["$where"] = f"{where_clause} AND ({state_filter})"
            else:
                params["$where"] = f"({state_filter})"
        
        df = self._fetch_socrata(dataset_id, params)
        
        # Select and rename columns
        columns = {
            "submission_date": "date",
            "state": "state",
            "tot_cases": "total_cases",
            "new_case": "new_cases",
            "tot_death": "total_deaths",
            "new_death": "new_deaths"
        }
        
        available_cols = [c for c in columns.keys() if c in df.columns]
        df = df[available_cols].rename(columns=columns)
        
        # Convert types
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
        
        numeric_cols = ["total_cases", "new_cases", "total_deaths", "new_deaths"]
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        
        return df
    
    def get_chronic_disease_indicators(
        self,
        conditions: List[str] = None,
        geography: str = "state",
        year: Optional[int] = None
    ) -> pd.DataFrame:
        """
        Get chronic disease indicator data.
        
        Args:
            conditions: List of conditions ['diabetes', 'obesity', 'heart_disease']
            geography: 'state' or 'national'
            year: Specific year (default: most recent)
            
        Returns:
            DataFrame with chronic disease data
        """
        conditions = conditions or ["diabetes", "obesity"]
        
        logger.info(f"Fetching chronic disease data: {conditions}")
        
        dataset_id = self.DATASETS["chronic_disease"]
        
        params = {
            "$limit": 50000,
        }
        
        # Filter by topic/condition
        condition_mapping = {
            "diabetes": "Diabetes",
            "obesity": "Overweight and Obesity",
            "heart_disease": "Cardiovascular Disease",
            "cancer": "Cancer",
            "asthma": "Asthma",
            "mental_health": "Mental Health"
        }
        
        topics = [condition_mapping.get(c, c) for c in conditions]
        topic_filter = " OR ".join([f"topic='{t}'" for t in topics])
        params["$where"] = f"({topic_filter})"
        
        if year:
            params["$where"] += f" AND yearstart={year}"
        
        df = self._fetch_socrata(dataset_id, params)
        
        # Clean and reshape
        if len(df) > 0:
            key_cols = [
                "yearstart", "locationabbr", "locationdesc", 
                "topic", "question", "datavalue"
            ]
            available = [c for c in key_cols if c in df.columns]
            df = df[available]
            
            df = df.rename(columns={
                "yearstart": "year",
                "locationabbr": "state_abbr",
                "locationdesc": "state_name",
                "datavalue": "value"
            })
            
            df["value"] = pd.to_numeric(df["value"], errors="coerce")
        
        return df
    
    def get_mortality(
        self,
        cause: str = "all",
        geography: str = "state",
        year_range: Tuple[int, int] = None,
        age_adjusted: bool = True
    ) -> pd.DataFrame:
        """
        Get mortality data by cause of death.
        
        Args:
            cause: Cause of death ('all', 'heart_disease', 'cancer', 'covid')
            geography: 'state' or 'national'
            year_range: (start_year, end_year) tuple
            age_adjusted: Use age-adjusted rates
            
        Returns:
            DataFrame with mortality data
        """
        logger.info(f"Fetching mortality data: {cause}")
        
        # This typically requires CDC WONDER which needs special access
        # Using the simpler Open Data mortality dataset
        dataset_id = self.DATASETS["mortality_underlying"]
        
        params = {
            "$limit": 50000
        }
        
        df = self._fetch_socrata(dataset_id, params)
        
        # Filter by cause if specified
        cause_mapping = {
            "heart_disease": "Diseases of heart",
            "cancer": "Malignant neoplasms",
            "covid": "COVID-19",
            "stroke": "Cerebrovascular diseases",
            "diabetes": "Diabetes mellitus"
        }
        
        if cause != "all" and cause in cause_mapping:
            if "cause_of_death" in df.columns:
                df = df[df["cause_of_death"].str.contains(cause_mapping[cause], na=False)]
        
        return df
    
    def get_vaccination_data(
        self,
        geography: str = "state",
        states: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        Get COVID-19 vaccination data.
        
        Args:
            geography: 'state' or 'county'
            states: Filter to specific states
            
        Returns:
            DataFrame with vaccination data
        """
        logger.info("Fetching vaccination data")
        
        dataset_id = self.DATASETS["covid_vaccinations"]
        
        params = {
            "$limit": 50000,
            "$order": "date DESC"
        }
        
        if states:
            state_filter = " OR ".join([f"location='{s}'" for s in states])
            params["$where"] = f"({state_filter})"
        
        df = self._fetch_socrata(dataset_id, params)
        
        return df
    
    def get_natality(
        self,
        geography: str = "state",
        year: Optional[int] = None
    ) -> pd.DataFrame:
        """
        Get birth/natality statistics.
        
        Args:
            geography: 'state' or 'county'
            year: Specific year
            
        Returns:
            DataFrame with natality data
        """
        logger.info("Fetching natality data")
        
        dataset_id = self.DATASETS["natality"]
        
        params = {"$limit": 50000}
        
        if year:
            params["$where"] = f"year={year}"
        
        return self._fetch_socrata(dataset_id, params)
    
    def list_datasets(self) -> pd.DataFrame:
        """List available CDC datasets."""
        datasets = [
            {"id": v, "name": k.replace("_", " ").title(), "key": k}
            for k, v in self.DATASETS.items()
        ]
        return pd.DataFrame(datasets)
    
    def _fetch_socrata(
        self,
        dataset_id: str,
        params: Dict
    ) -> pd.DataFrame:
        """Fetch data from CDC Socrata Open Data Portal."""
        self._apply_rate_limit()
        
        url = f"{self.OPEN_DATA_URL}/{dataset_id}.json"
        
        response = self.session.get(url, params=params, timeout=60)
        response.raise_for_status()
        
        data = response.json()
        
        if not data:
            logger.warning(f"No data returned for dataset {dataset_id}")
            return pd.DataFrame()
        
        return pd.DataFrame(data)
    
    def _apply_rate_limit(self) -> None:
        """Apply rate limiting between requests."""
        elapsed = time.time() - self._last_request_time
        delay = 0.5 if self.app_token else 1.0
        if elapsed < delay:
            time.sleep(delay - elapsed)
        self._last_request_time = time.time()
