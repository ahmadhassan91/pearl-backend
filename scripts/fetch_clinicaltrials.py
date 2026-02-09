#!/usr/bin/env python3
"""
ClinicalTrials.gov API Data Fetcher
====================================

Fetches clinical trial metadata from the ClinicalTrials.gov v2 API.
This data is used for "macro credibility" charts, not for participant-level model training.

API Documentation: https://clinicaltrials.gov/data-api/api

Usage:
    python scripts/fetch_clinicaltrials.py [--condition tuberculosis] [--max-studies 100]
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from time import sleep

import requests
import pandas as pd


# API Configuration
CTG_API_BASE = "https://clinicaltrials.gov/api/v2"
CTG_STUDIES_ENDPOINT = f"{CTG_API_BASE}/studies"


def get_project_root() -> Path:
    """Get the project root directory."""
    return Path(__file__).parent.parent


def fetch_studies(
    condition: str,
    max_studies: int = 100,
    page_size: int = 50
) -> list[dict]:
    """
    Fetch studies from ClinicalTrials.gov API.
    
    Args:
        condition: Medical condition to search for
        max_studies: Maximum number of studies to fetch
        page_size: Number of studies per API request
    
    Returns:
        List of study dictionaries
    """
    print(f"Fetching studies for condition: {condition}")
    
    studies = []
    page_token = None
    
    # Fields to fetch
    fields = [
        "NCTId",
        "StudyType",
        "Phase",
        "EnrollmentCount",
        "StartDate",
        "CompletionDate",
        "OverallStatus",
        "LocationCity",
        "LocationCountry",
        "BriefTitle",
        "Condition",
        "LeadSponsorName"
    ]
    
    while len(studies) < max_studies:
        params = {
            "query.cond": condition,
            "fields": ",".join(fields),
            "pageSize": min(page_size, max_studies - len(studies)),
            "format": "json"
        }
        
        if page_token:
            params["pageToken"] = page_token
        
        try:
            response = requests.get(CTG_STUDIES_ENDPOINT, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            # Extract studies from response
            if "studies" in data:
                for study in data["studies"]:
                    # Flatten the nested structure
                    protocol = study.get("protocolSection", {})
                    id_module = protocol.get("identificationModule", {})
                    status_module = protocol.get("statusModule", {})
                    design_module = protocol.get("designModule", {})
                    desc_module = protocol.get("descriptionModule", {})
                    sponsor_module = protocol.get("sponsorCollaboratorsModule", {})
                    contacts_module = protocol.get("contactsLocationsModule", {})
                    conditions_module = protocol.get("conditionsModule", {})
                    
                    # Extract enrollment
                    enrollment_info = design_module.get("enrollmentInfo", {})
                    enrollment_count = enrollment_info.get("count", None)
                    
                    # Extract locations
                    locations = contacts_module.get("locations", [])
                    location_cities = []
                    location_countries = []
                    for loc in locations[:5]:  # Limit to first 5 locations
                        if "city" in loc:
                            location_cities.append(loc["city"])
                        if "country" in loc:
                            location_countries.append(loc["country"])
                    
                    # Extract phases
                    phases = design_module.get("phases", [])
                    phase = phases[0] if phases else None
                    
                    # Extract lead sponsor
                    lead_sponsor = sponsor_module.get("leadSponsor", {})
                    sponsor_name = lead_sponsor.get("name", None)
                    
                    # Extract conditions
                    conditions = conditions_module.get("conditions", [])
                    
                    study_record = {
                        "nct_id": id_module.get("nctId"),
                        "brief_title": id_module.get("briefTitle"),
                        "study_type": design_module.get("studyType"),
                        "phase": phase,
                        "enrollment_count": enrollment_count,
                        "start_date": status_module.get("startDateStruct", {}).get("date"),
                        "completion_date": status_module.get("completionDateStruct", {}).get("date"),
                        "overall_status": status_module.get("overallStatus"),
                        "location_cities": location_cities,
                        "location_countries": list(set(location_countries)),
                        "conditions": conditions,
                        "lead_sponsor": sponsor_name
                    }
                    
                    studies.append(study_record)
            
            # Check for next page
            page_token = data.get("nextPageToken")
            if not page_token:
                break
            
            print(f"  Fetched {len(studies)} studies...")
            
            # Rate limiting - be respectful of the API
            sleep(0.5)
            
        except requests.exceptions.RequestException as e:
            print(f"ERROR: API request failed: {e}")
            break
        except json.JSONDecodeError as e:
            print(f"ERROR: Failed to parse API response: {e}")
            break
    
    print(f"Total studies fetched: {len(studies)}")
    return studies


def save_raw_data(studies: list[dict], output_dir: Path, condition: str) -> None:
    """Save raw JSON data."""
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_file = output_dir / f"ctg_{condition.replace(' ', '_').lower()}_raw.json"
    
    data = {
        "fetched_at": datetime.now().isoformat(),
        "condition": condition,
        "count": len(studies),
        "studies": studies
    }
    
    with open(output_file, "w") as f:
        json.dump(data, f, indent=2)
    
    print(f"Saved raw JSON to: {output_file}")


def create_normalized_csv(studies: list[dict], output_dir: Path) -> pd.DataFrame:
    """Create normalized CSV from studies."""
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Flatten the data
    rows = []
    for study in studies:
        row = {
            "nct_id": study["nct_id"],
            "brief_title": study["brief_title"],
            "study_type": study["study_type"],
            "phase": study["phase"],
            "enrollment_count": study["enrollment_count"],
            "start_date": study["start_date"],
            "completion_date": study["completion_date"],
            "overall_status": study["overall_status"],
            "location_cities": "; ".join(study.get("location_cities", [])),
            "location_countries": "; ".join(study.get("location_countries", [])),
            "num_locations": len(study.get("location_cities", [])),
            "conditions": "; ".join(study.get("conditions", [])),
            "lead_sponsor": study["lead_sponsor"]
        }
        rows.append(row)
    
    df = pd.DataFrame(rows)
    
    # Save to CSV
    output_file = output_dir / "ctg_trials.csv"
    df.to_csv(output_file, index=False)
    print(f"Saved normalized CSV to: {output_file}")
    
    # Print summary statistics
    print("\nSummary Statistics:")
    print(f"  Total trials: {len(df)}")
    print(f"  Study types: {df['study_type'].value_counts().to_dict()}")
    print(f"  Phases: {df['phase'].value_counts().to_dict()}")
    print(f"  Status: {df['overall_status'].value_counts().head(5).to_dict()}")
    
    if df['enrollment_count'].notna().any():
        print(f"  Avg enrollment: {df['enrollment_count'].mean():.0f}")
        print(f"  Median enrollment: {df['enrollment_count'].median():.0f}")
    
    return df


def main():
    parser = argparse.ArgumentParser(
        description='Fetch clinical trial metadata from ClinicalTrials.gov'
    )
    parser.add_argument(
        '--condition',
        type=str,
        default='tuberculosis',
        help='Medical condition to search for (default: tuberculosis)'
    )
    parser.add_argument(
        '--max-studies',
        type=int,
        default=100,
        help='Maximum number of studies to fetch (default: 100)'
    )
    parser.add_argument(
        '--output-raw-dir',
        type=str,
        default=None,
        help='Directory for raw JSON output'
    )
    parser.add_argument(
        '--output-processed-dir',
        type=str,
        default=None,
        help='Directory for processed CSV output'
    )
    
    args = parser.parse_args()
    
    project_root = get_project_root()
    
    raw_dir = Path(args.output_raw_dir) if args.output_raw_dir else project_root / 'data' / 'raw' / 'ctg'
    processed_dir = Path(args.output_processed_dir) if args.output_processed_dir else project_root / 'data' / 'processed'
    
    print("=" * 60)
    print("  ClinicalTrials.gov API Data Fetcher")
    print("=" * 60)
    print(f"  Condition:     {args.condition}")
    print(f"  Max studies:   {args.max_studies}")
    print(f"  Raw output:    {raw_dir}")
    print(f"  Processed:     {processed_dir}")
    print("=" * 60)
    print()
    
    # Fetch studies
    studies = fetch_studies(args.condition, args.max_studies)
    
    if not studies:
        print("No studies fetched. Check your internet connection and try again.")
        sys.exit(1)
    
    # Save raw data
    save_raw_data(studies, raw_dir, args.condition)
    
    # Create normalized CSV
    create_normalized_csv(studies, processed_dir)
    
    print()
    print("=" * 60)
    print("  ClinicalTrials.gov data fetch complete!")
    print("=" * 60)


if __name__ == '__main__':
    main()
