"""
Example: Health Indicators Analysis with CDC Data

Demonstrates fetching and analyzing chronic disease data from CDC.

Author: Mir Md Tasnim Alam
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from src.cdc_scraper import CDCScraper


def main():
    """Run health indicators analysis."""
    
    # Initialize scraper
    cdc = CDCScraper()
    
    print("="*60)
    print("HEALTH INDICATORS ANALYSIS - CDC Data")
    print("="*60)
    
    # 1. List available datasets
    print("\n1. Available CDC Datasets:")
    datasets = cdc.list_datasets()
    for _, row in datasets.iterrows():
        print(f"   - {row['name']} ({row['key']})")
    
    # 2. Chronic disease indicators
    print("\n2. Fetching chronic disease indicators...")
    
    chronic = cdc.get_chronic_disease_indicators(
        conditions=["diabetes", "obesity"],
        geography="state"
    )
    
    print(f"   Retrieved {len(chronic)} records")
    
    if len(chronic) > 0:
        # Show sample of data
        print("\n   Sample data columns:", chronic.columns.tolist()[:5])
        print(f"   Topics covered: {chronic['topic'].unique()[:5] if 'topic' in chronic.columns else 'N/A'}")
    
    # 3. COVID-19 data
    print("\n3. Fetching COVID-19 data...")
    
    covid = cdc.get_covid_data(
        geography="state",
        metrics=["cases", "deaths"],
        states=["OH", "MI", "IN", "IL", "WI"]  # Midwest states
    )
    
    print(f"   Retrieved {len(covid)} records")
    
    if len(covid) > 0:
        # Summarize by state
        print("\n   COVID-19 Summary by State (Latest Available):")
        
        latest = covid.sort_values("date").groupby("state").last()
        
        for state, row in latest.head().iterrows():
            cases = row.get("total_cases", "N/A")
            deaths = row.get("total_deaths", "N/A")
            
            if isinstance(cases, (int, float)):
                cases = f"{cases:,.0f}"
            if isinstance(deaths, (int, float)):
                deaths = f"{deaths:,.0f}"
            
            print(f"      {state}: Cases={cases}, Deaths={deaths}")
    
    # 4. Vaccination data
    print("\n4. Fetching vaccination data...")
    
    vacc = cdc.get_vaccination_data(
        geography="state",
        states=["OH"]
    )
    
    print(f"   Retrieved {len(vacc)} vaccination records for Ohio")
    
    if len(vacc) > 0:
        print(f"   Columns: {vacc.columns.tolist()[:5]}...")
    
    print("\n" + "="*60)
    print("Analysis complete!")
    print("="*60)
    
    # Export COVID data
    if len(covid) > 0:
        output_file = "covid_midwest_states.csv"
        covid.to_csv(output_file, index=False)
        print(f"\nExported COVID data to: {output_file}")


if __name__ == "__main__":
    main()
