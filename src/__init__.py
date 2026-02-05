"""
Federal Data Scraper

A toolkit for scraping and processing federal government datasets.

Author: Mir Md Tasnim Alam
https://github.com/tasnim966937
"""

from .bls_scraper import BLSScraper, get_bls_api_key
from .cdc_scraper import CDCScraper
from .epa_scraper import EPAScraper

__version__ = "1.0.0"
__author__ = "Mir Md Tasnim Alam"

__all__ = [
    "BLSScraper",
    "CDCScraper", 
    "EPAScraper",
    "get_bls_api_key"
]
