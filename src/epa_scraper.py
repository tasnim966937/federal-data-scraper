"""
EPA Scraper - Environmental Protection Agency data extraction.

Author: Mir Md Tasnim Alam
"""

import os
import logging
import time
from typing import Dict, List, Optional
from datetime import datetime

import requests
import pandas as pd

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EPAScraper:
    """
    EPA Air Quality System (AQS) data scraper.
    
    Extracts air quality monitoring data:
    - Criteria pollutants (PM2.5, PM10, O3, NO2, SO2, CO)
    - Air Quality Index (AQI)
    - Monitor metadata
    
    API Documentation: https://aqs.epa.gov/aqsweb/documents/data_api.html
    """
    
    BASE_URL = "https://aqs.epa.gov/data/api"
    
    # Parameter codes for common pollutants
    PARAMETERS = {
        "PM2.5": "88101",
        "PM10": "81102",
        "Ozone": "44201",
        "O3": "44201",
        "NO2": "42602",
        "SO2": "42401",
        "CO": "42101",
        "Lead": "14129"
    }
    
    # AQI breakpoints for PM2.5
    PM25_AQI_BREAKPOINTS = [
        (0, 12.0, 0, 50),      # Good
        (12.1, 35.4, 51, 100), # Moderate
        (35.5, 55.4, 101, 150), # Unhealthy for Sensitive
        (55.5, 150.4, 151, 200), # Unhealthy
        (150.5, 250.4, 201, 300), # Very Unhealthy
        (250.5, 500.4, 301, 500)  # Hazardous
    ]
    
    def __init__(self, email: Optional[str] = None, api_key: Optional[str] = None):
        """
        Initialize EPA scraper.
        
        Args:
            email: Email address registered with AQS.
            api_key: AQS API key (get from https://aqs.epa.gov/aqsweb/documents/data_api.html)
        """
        self.email = email or os.environ.get("EPA_EMAIL")
        self.api_key = api_key or os.environ.get("EPA_API_KEY")
        
        self.session = requests.Session()
        self._last_request_time = 0
        
        logger.info("EPA Scraper initialized")
    
    def get_air_quality(
        self,
        parameter: str,
        state: str,
        start_date: str,
        end_date: str,
        county: Optional[str] = None,
        return_type: str = "daily"
    ) -> pd.DataFrame:
        """
        Get air quality measurements.
        
        Args:
            parameter: Pollutant name or code ('PM2.5', 'Ozone', etc.)
            state: State FIPS code (e.g., '39' for Ohio)
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            county: Optional county FIPS code
            return_type: 'daily', 'annual', or 'sample'
            
        Returns:
            DataFrame with air quality data
        """
        logger.info(f"Fetching {parameter} data for state {state}: {start_date} to {end_date}")
        
        # Get parameter code
        param_code = self.PARAMETERS.get(parameter.upper(), parameter)
        
        # Build API endpoint
        if return_type == "daily":
            endpoint = "dailyData/byState"
        elif return_type == "annual":
            endpoint = "annualData/byState"
        else:
            endpoint = "sampleData/byState"
        
        params = {
            "email": self.email,
            "key": self.api_key,
            "param": param_code,
            "bdate": start_date.replace("-", ""),
            "edate": end_date.replace("-", ""),
            "state": state
        }
        
        if county:
            endpoint = endpoint.replace("byState", "byCounty")
            params["county"] = county
        
        data = self._fetch_api(endpoint, params)
        
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        
        # Parse dates
        if "date_local" in df.columns:
            df["date"] = pd.to_datetime(df["date_local"])
        
        # Convert numeric columns
        numeric_cols = ["arithmetic_mean", "first_max_value", "aqi"]
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        
        return df
    
    def get_monitors(
        self,
        parameter: str,
        state: str,
        county: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Get air quality monitoring site metadata.
        
        Args:
            parameter: Pollutant name or code
            state: State FIPS code
            county: Optional county FIPS code
            
        Returns:
            DataFrame with monitor information
        """
        logger.info(f"Fetching monitors for {parameter} in state {state}")
        
        param_code = self.PARAMETERS.get(parameter.upper(), parameter)
        
        endpoint = "monitors/byState" if not county else "monitors/byCounty"
        
        params = {
            "email": self.email,
            "key": self.api_key,
            "param": param_code,
            "bdate": "20200101",
            "edate": datetime.now().strftime("%Y%m%d"),
            "state": state
        }
        
        if county:
            params["county"] = county
        
        data = self._fetch_api(endpoint, params)
        
        return pd.DataFrame(data) if data else pd.DataFrame()
    
    def get_annual_summary(
        self,
        parameter: str,
        state: str,
        start_year: int,
        end_year: Optional[int] = None
    ) -> pd.DataFrame:
        """
        Get annual summary statistics.
        
        Args:
            parameter: Pollutant name or code
            state: State FIPS code
            start_year: Start year
            end_year: End year (default: current year)
            
        Returns:
            DataFrame with annual statistics
        """
        end_year = end_year or datetime.now().year
        
        logger.info(f"Fetching annual summary for {parameter}: {start_year}-{end_year}")
        
        param_code = self.PARAMETERS.get(parameter.upper(), parameter)
        
        params = {
            "email": self.email,
            "key": self.api_key,
            "param": param_code,
            "bdate": f"{start_year}0101",
            "edate": f"{end_year}1231",
            "state": state
        }
        
        data = self._fetch_api("annualData/byState", params)
        
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        
        # Select key columns
        key_cols = [
            "year", "state_code", "county_code", "site_number",
            "parameter_name", "arithmetic_mean", "arithmetic_standard_dev",
            "first_max_value", "second_max_value", "ninety_eighth_percentile",
            "valid_day_count", "observation_count"
        ]
        
        available = [c for c in key_cols if c in df.columns]
        df = df[available]
        
        return df
    
    def calculate_aqi(self, pm25_value: float) -> Dict:
        """
        Calculate AQI from PM2.5 concentration.
        
        Args:
            pm25_value: PM2.5 concentration in µg/m³
            
        Returns:
            Dict with AQI value and category
        """
        for bp_lo, bp_hi, aqi_lo, aqi_hi in self.PM25_AQI_BREAKPOINTS:
            if bp_lo <= pm25_value <= bp_hi:
                aqi = ((aqi_hi - aqi_lo) / (bp_hi - bp_lo)) * (pm25_value - bp_lo) + aqi_lo
                
                if aqi <= 50:
                    category = "Good"
                    color = "Green"
                elif aqi <= 100:
                    category = "Moderate"
                    color = "Yellow"
                elif aqi <= 150:
                    category = "Unhealthy for Sensitive Groups"
                    color = "Orange"
                elif aqi <= 200:
                    category = "Unhealthy"
                    color = "Red"
                elif aqi <= 300:
                    category = "Very Unhealthy"
                    color = "Purple"
                else:
                    category = "Hazardous"
                    color = "Maroon"
                
                return {
                    "aqi": round(aqi),
                    "category": category,
                    "color": color,
                    "pm25": pm25_value
                }
        
        return {"aqi": None, "category": "Out of Range", "pm25": pm25_value}
    
    def list_parameters(self) -> pd.DataFrame:
        """List available parameter codes."""
        return pd.DataFrame([
            {"name": k, "code": v}
            for k, v in self.PARAMETERS.items()
        ])
    
    def _fetch_api(self, endpoint: str, params: Dict) -> List[Dict]:
        """Fetch data from AQS API."""
        self._apply_rate_limit()
        
        url = f"{self.BASE_URL}/{endpoint}"
        
        response = self.session.get(url, params=params, timeout=60)
        response.raise_for_status()
        
        result = response.json()
        
        # Check for API errors
        if "Header" in result:
            status = result["Header"][0].get("status")
            if status != "Success":
                logger.error(f"API error: {result['Header']}")
                return []
        
        return result.get("Data", [])
    
    def _apply_rate_limit(self) -> None:
        """Apply rate limiting between requests."""
        elapsed = time.time() - self._last_request_time
        if elapsed < 1.0:  # EPA has strict rate limits
            time.sleep(1.0 - elapsed)
        self._last_request_time = time.time()
