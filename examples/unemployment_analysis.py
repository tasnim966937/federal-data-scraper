"""
Example: Unemployment Analysis with BLS Data

Demonstrates fetching and analyzing unemployment data from
the Bureau of Labor Statistics.

Author: Mir Md Tasnim Alam
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from src.bls_scraper import BLSScraper


def main():
    """Run unemployment analysis."""
    
    # Initialize scraper
    bls = BLSScraper()
    
    print("="*60)
    print("UNEMPLOYMENT ANALYSIS - Bureau of Labor Statistics")
    print("="*60)
    
    # 1. National unemployment trend
    print("\n1. Fetching national unemployment rate...")
    national = bls.get_unemployment(
        geography="national",
        start_year=2019,
        end_year=2024
    )
    
    print(f"   Retrieved {len(national)} data points")
    
    # Calculate annual averages
    if len(national) > 0:
        annual_avg = national.groupby("year")["value"].mean()
        print("\n   Annual Average Unemployment Rate:")
        for year, rate in annual_avg.items():
            print(f"      {year}: {rate:.1f}%")
    
    # 2. State-level comparison
    print("\n2. Fetching state unemployment rates...")
    
    # Midwest states
    midwest_states = ["17", "18", "26", "39", "55"]  # IL, IN, MI, OH, WI
    
    states = bls.get_unemployment(
        geography="state",
        states=midwest_states,
        start_year=2023,
        end_year=2024
    )
    
    print(f"   Retrieved {len(states)} data points")
    
    if len(states) > 0:
        # Most recent by state
        latest = states.sort_values("date").groupby("state_fips").last()
        
        state_names = {
            "17": "Illinois",
            "18": "Indiana",
            "26": "Michigan",
            "39": "Ohio",
            "55": "Wisconsin"
        }
        
        print("\n   Latest State Unemployment Rates:")
        for fips, row in latest.iterrows():
            name = state_names.get(fips, fips)
            print(f"      {name}: {row['value']:.1f}%")
    
    # 3. Consumer Price Index
    print("\n3. Fetching CPI data...")
    cpi = bls.get_cpi(
        start_year=2020,
        end_year=2024,
        item="all"
    )
    
    print(f"   Retrieved {len(cpi)} data points")
    
    if len(cpi) > 0:
        # Calculate year-over-year inflation
        cpi_monthly = cpi.sort_values("date").set_index("date")
        cpi_monthly["yoy_change"] = cpi_monthly["value"].pct_change(12) * 100
        
        # Get recent inflation
        recent = cpi_monthly.dropna().tail(12)
        
        print("\n   Recent Year-over-Year Inflation:")
        for date, row in recent.iterrows():
            print(f"      {date.strftime('%Y-%m')}: {row['yoy_change']:.1f}%")
    
    # 4. Employment by industry
    print("\n4. Fetching employment by industry...")
    
    industries = ["manufacturing", "healthcare", "construction"]
    
    for industry in industries:
        emp = bls.get_employment_by_industry(
            industry=industry,
            start_year=2023,
            end_year=2024
        )
        
        if len(emp) > 0:
            latest = emp.sort_values("date").iloc[-1]
            print(f"   {industry.title()}: {latest['value']:,.0f} thousand employees")
    
    print("\n" + "="*60)
    print("Analysis complete!")
    print("="*60)
    
    # Export sample data
    if len(national) > 0:
        output_file = "unemployment_national.csv"
        national.to_csv(output_file, index=False)
        print(f"\nExported national data to: {output_file}")


if __name__ == "__main__":
    main()
