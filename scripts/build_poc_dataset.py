#!/usr/bin/env python3
"""
Build PoC Dataset from Synthea Output
=====================================

Transforms raw Synthea CSV data into the CITE Drop-Off Prediction schema:
- participants
- visits
- contact_events (simulated)
- demographics
- sites (simulated)

Usage:
    python scripts/build_poc_dataset.py [--synthea-dir data/raw/synthea/csv]
"""

import argparse
import hashlib
import json
import os
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

# Ensure reproducibility
RANDOM_SEED = 42
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)


def get_project_root() -> Path:
    """Get the project root directory."""
    return Path(__file__).parent.parent


def load_synthea_data(synthea_dir: Path) -> dict[str, pd.DataFrame]:
    """Load Synthea CSV files into DataFrames."""
    print(f"Loading Synthea data from: {synthea_dir}")
    
    required_files = ['patients.csv', 'encounters.csv', 'conditions.csv']
    optional_files = ['medications.csv', 'procedures.csv', 'observations.csv']
    
    data = {}
    
    for filename in required_files:
        filepath = synthea_dir / filename
        if not filepath.exists():
            print(f"ERROR: Required file not found: {filepath}")
            sys.exit(1)
        data[filename.replace('.csv', '')] = pd.read_csv(filepath)
        print(f"  Loaded {filename}: {len(data[filename.replace('.csv', '')])} rows")
    
    for filename in optional_files:
        filepath = synthea_dir / filename
        if filepath.exists():
            data[filename.replace('.csv', '')] = pd.read_csv(filepath)
            print(f"  Loaded {filename}: {len(data[filename.replace('.csv', '')])} rows")
    
    return data


def create_sites(num_sites: int = 5) -> pd.DataFrame:
    """Create simulated clinical trial sites."""
    sites = []
    site_names = [
        "Boston General Hospital",
        "Cambridge Clinical Research Center",
        "MIT Medical Center",
        "Brigham Research Institute",
        "Massachusetts General Clinical Trials"
    ]
    
    for i in range(num_sites):
        sites.append({
            'site_id': f'SITE-{i+1:03d}',
            'site_name': site_names[i] if i < len(site_names) else f'Clinical Site {i+1}',
            'city': 'Boston',
            'state': 'MA',
            'country': 'USA',
            'baseline_dropout_rate': round(random.uniform(0.10, 0.25), 3),
            'capacity': random.randint(50, 200),
            'created_at': datetime.now().isoformat()
        })
    
    return pd.DataFrame(sites)


def create_participants(patients_df: pd.DataFrame, sites_df: pd.DataFrame) -> pd.DataFrame:
    """Transform Synthea patients into trial participants."""
    print("Creating participants...")
    
    participants = []
    site_ids = sites_df['site_id'].tolist()
    
    # Language distribution (weighted)
    languages = ['en', 'es', 'zh', 'pt', 'vi']
    language_weights = [0.70, 0.15, 0.07, 0.05, 0.03]
    
    for _, patient in patients_df.iterrows():
        # Generate deterministic participant ID from patient ID
        patient_id = str(patient.get('Id', patient.get('ID', '')))
        participant_id = hashlib.sha256(patient_id.encode()).hexdigest()[:12].upper()
        
        # Parse birthdate to calculate age
        birthdate = pd.to_datetime(patient.get('BIRTHDATE', '1980-01-01'))
        reference_date = datetime(2024, 1, 1)
        age = (reference_date - birthdate).days // 365
        
        # Create age bands
        if age < 30:
            age_band = '18-29'
        elif age < 45:
            age_band = '30-44'
        elif age < 60:
            age_band = '45-59'
        elif age < 75:
            age_band = '60-74'
        else:
            age_band = '75+'
        
        # Map sex
        sex = patient.get('GENDER', 'M')
        if sex not in ['M', 'F']:
            sex = 'M' if random.random() < 0.5 else 'F'
        
        # Assign to site (weighted by capacity)
        site_id = random.choice(site_ids)
        
        # Generate enrollment date (between 2021-2024)
        enrollment_date = datetime(2021, 1, 1) + timedelta(
            days=random.randint(0, 365 * 3)
        )
        
        # Simulate distance to site (km)
        distance_km = round(np.random.exponential(15) + 1, 1)  # Most are close
        distance_km = min(distance_km, 100)  # Cap at 100km
        
        # Select language
        language = random.choices(languages, weights=language_weights, k=1)[0]
        
        participants.append({
            'id': participant_id,
            'site_id': site_id,
            'original_patient_id': patient_id,
            'enrollment_date': enrollment_date.strftime('%Y-%m-%d'),
            'age_band': age_band,
            'sex': sex,
            'language': language,
            'distance_km': distance_km,
            'created_at': datetime.now().isoformat()
        })
    
    df = pd.DataFrame(participants)
    print(f"  Created {len(df)} participants")
    return df


def create_visits(
    encounters_df: pd.DataFrame, 
    participants_df: pd.DataFrame,
    min_visits_per_participant: int = 3,
    max_visits_per_participant: int = 15
) -> tuple[pd.DataFrame, dict]:
    """
    Create scheduled visits from Synthea encounters.
    Returns visits DataFrame and a lookup of participant missed visits for contact simulation.
    """
    print("Creating visits...")
    
    # Create lookup from original patient ID to participant ID
    patient_to_participant = dict(zip(
        participants_df['original_patient_id'].astype(str),
        participants_df['id']
    ))
    
    visits = []
    missed_visits_lookup = {}  # participant_id -> list of missed visit dates
    
    visit_types = ['baseline', 'follow_up', 'treatment', 'assessment', 'final']
    
    # Group encounters by patient
    encounter_groups = encounters_df.groupby('PATIENT')
    
    for patient_id, group in encounter_groups:
        patient_id_str = str(patient_id)
        if patient_id_str not in patient_to_participant:
            continue
        
        participant_id = patient_to_participant[patient_id_str]
        
        # Sample encounters to create scheduled visits
        encounter_dates = pd.to_datetime(group['START']).sort_values()
        
        # Limit number of visits
        num_visits = min(len(encounter_dates), random.randint(
            min_visits_per_participant, max_visits_per_participant
        ))
        
        if num_visits < min_visits_per_participant:
            # Generate additional scheduled visits
            if len(encounter_dates) > 0:
                last_date = encounter_dates.iloc[-1]
            else:
                last_date = datetime(2023, 1, 1)
            
            for i in range(min_visits_per_participant - num_visits):
                encounter_dates = pd.concat([
                    encounter_dates,
                    pd.Series([last_date + timedelta(days=30 * (i + 1))])
                ])
            num_visits = min_visits_per_participant
        
        # Sample dates for visits
        sampled_dates = encounter_dates.iloc[:num_visits]
        missed_visits_lookup[participant_id] = []
        
        for i, enc_date in enumerate(sampled_dates):
            visit_id = hashlib.sha256(
                f"{participant_id}-{i}".encode()
            ).hexdigest()[:12].upper()
            
            scheduled_date = enc_date
            if isinstance(scheduled_date, str):
                scheduled_date = pd.to_datetime(scheduled_date)
            
            # Determine if visit was completed (simulate ~15% miss rate)
            # Higher miss rate for later visits
            base_miss_rate = 0.10
            visit_position_factor = min(i * 0.02, 0.15)  # Increases with visit number
            miss_rate = base_miss_rate + visit_position_factor
            
            completed = random.random() > miss_rate
            
            if completed:
                # Completed within 0-3 days of scheduled
                completed_date = scheduled_date + timedelta(days=random.randint(0, 3))
            else:
                completed_date = None
                missed_visits_lookup[participant_id].append(scheduled_date)
            
            # Assign visit type
            if i == 0:
                visit_type = 'baseline'
            elif i == num_visits - 1:
                visit_type = 'final'
            else:
                visit_type = random.choice(['follow_up', 'treatment', 'assessment'])
            
            visits.append({
                'id': visit_id,
                'participant_id': participant_id,
                'scheduled_date': scheduled_date.strftime('%Y-%m-%d'),
                'completed': completed,
                'completed_date': completed_date.strftime('%Y-%m-%d') if completed_date else None,
                'visit_type': visit_type
            })
    
    df = pd.DataFrame(visits)
    print(f"  Created {len(df)} visits")
    print(f"  Completion rate: {df['completed'].mean():.1%}")
    return df, missed_visits_lookup


def create_contact_events(
    missed_visits_lookup: dict,
    participants_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Simulate contact events (call logs) for missed visits.
    
    Rules:
    - If a visit is missed: generate 1-3 call attempts within 7 days
    - Outcome distribution: 50% no_answer, 30% voicemail, 20% answered
    - If answered: participant is more likely to complete next visit
    """
    print("Creating contact events (simulated call logs)...")
    
    contacts = []
    outcomes = ['no_answer', 'voicemail', 'answered']
    outcome_weights = [0.50, 0.30, 0.20]
    
    for participant_id, missed_dates in missed_visits_lookup.items():
        for missed_date in missed_dates:
            if isinstance(missed_date, str):
                missed_date = pd.to_datetime(missed_date)
            
            # Generate 1-3 call attempts
            num_calls = random.randint(1, 3)
            
            for call_num in range(num_calls):
                contact_id = hashlib.sha256(
                    f"{participant_id}-{missed_date}-{call_num}".encode()
                ).hexdigest()[:12].upper()
                
                # Call happens within 7 days of missed visit
                days_after = random.randint(1, 7)
                call_timestamp = missed_date + timedelta(
                    days=days_after,
                    hours=random.randint(9, 17),
                    minutes=random.randint(0, 59)
                )
                
                outcome = random.choices(outcomes, weights=outcome_weights, k=1)[0]
                
                # Duration depends on outcome
                if outcome == 'no_answer':
                    duration = random.randint(15, 30)  # Ring time
                elif outcome == 'voicemail':
                    duration = random.randint(30, 120)  # Message time
                else:  # answered
                    duration = random.randint(60, 600)  # Conversation time
                
                contacts.append({
                    'id': contact_id,
                    'participant_id': participant_id,
                    'timestamp': call_timestamp.isoformat(),
                    'outcome': outcome,
                    'duration_seconds': duration
                })
    
    df = pd.DataFrame(contacts)
    print(f"  Created {len(df)} contact events")
    
    if len(df) > 0:
        outcome_dist = df['outcome'].value_counts(normalize=True)
        print(f"  Outcome distribution:")
        for outcome, pct in outcome_dist.items():
            print(f"    {outcome}: {pct:.1%}")
    
    return df


def create_demographics(participants_df: pd.DataFrame) -> pd.DataFrame:
    """Extract demographics view from participants."""
    print("Creating demographics summary...")
    
    demographics = participants_df[[
        'id', 'age_band', 'sex', 'language', 'distance_km'
    ]].copy()
    demographics.rename(columns={'id': 'participant_id'}, inplace=True)
    
    print(f"  Demographics summary:")
    print(f"    Age bands: {demographics['age_band'].value_counts().to_dict()}")
    print(f"    Sex: {demographics['sex'].value_counts().to_dict()}")
    print(f"    Language: {demographics['language'].value_counts().to_dict()}")
    
    return demographics


def save_datasets(
    output_dir: Path,
    sites: pd.DataFrame,
    participants: pd.DataFrame,
    visits: pd.DataFrame,
    contacts: pd.DataFrame,
    demographics: pd.DataFrame
) -> None:
    """Save all datasets to CSV."""
    print(f"\nSaving datasets to: {output_dir}")
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    sites.to_csv(output_dir / 'sites.csv', index=False)
    print(f"  Saved sites.csv: {len(sites)} rows")
    
    # Remove original_patient_id before saving (internal use only)
    participants_export = participants.drop(columns=['original_patient_id'])
    participants_export.to_csv(output_dir / 'participants.csv', index=False)
    print(f"  Saved participants.csv: {len(participants)} rows")
    
    visits.to_csv(output_dir / 'visits.csv', index=False)
    print(f"  Saved visits.csv: {len(visits)} rows")
    
    contacts.to_csv(output_dir / 'contact_events.csv', index=False)
    print(f"  Saved contact_events.csv: {len(contacts)} rows")
    
    demographics.to_csv(output_dir / 'demographics.csv', index=False)
    print(f"  Saved demographics.csv: {len(demographics)} rows")
    
    # Save data dictionary
    data_dict = {
        'generated_at': datetime.now().isoformat(),
        'seed': RANDOM_SEED,
        'tables': {
            'sites': {
                'rows': len(sites),
                'columns': list(sites.columns)
            },
            'participants': {
                'rows': len(participants),
                'columns': list(participants_export.columns)
            },
            'visits': {
                'rows': len(visits),
                'columns': list(visits.columns),
                'completion_rate': float(visits['completed'].mean())
            },
            'contact_events': {
                'rows': len(contacts),
                'columns': list(contacts.columns)
            },
            'demographics': {
                'rows': len(demographics),
                'columns': list(demographics.columns)
            }
        }
    }
    
    with open(output_dir / 'data_dictionary.json', 'w') as f:
        json.dump(data_dict, f, indent=2)
    print(f"  Saved data_dictionary.json")


def generate_synthetic_without_synthea(output_dir: Path, num_participants: int = 1000) -> None:
    """
    Generate fully synthetic data when Synthea data is not available.
    This is a fallback for quick testing.
    """
    print("Synthea data not found. Generating fully synthetic data...")
    
    # Create sites
    sites = create_sites(num_sites=5)
    
    # Generate synthetic patients
    patients_data = []
    for i in range(num_participants):
        birth_year = random.randint(1945, 2000)
        patients_data.append({
            'Id': f'SYNTH-{i:06d}',
            'BIRTHDATE': f'{birth_year}-{random.randint(1,12):02d}-{random.randint(1,28):02d}',
            'GENDER': random.choice(['M', 'F'])
        })
    
    patients_df = pd.DataFrame(patients_data)
    
    # Create participants
    participants = create_participants(patients_df, sites)
    
    # Generate synthetic encounters
    encounters_data = []
    for i, patient in patients_df.iterrows():
        num_enc = random.randint(5, 15)
        base_date = datetime(2022, 1, 1) + timedelta(days=random.randint(0, 365))
        
        for j in range(num_enc):
            enc_date = base_date + timedelta(days=j * random.randint(14, 45))
            encounters_data.append({
                'PATIENT': patient['Id'],
                'START': enc_date.strftime('%Y-%m-%d')
            })
    
    encounters_df = pd.DataFrame(encounters_data)
    
    # Create visits
    visits, missed_lookup = create_visits(encounters_df, participants)
    
    # Create contacts
    contacts = create_contact_events(missed_lookup, participants)
    
    # Create demographics
    demographics = create_demographics(participants)
    
    # Save all
    save_datasets(output_dir, sites, participants, visits, contacts, demographics)


def main():
    parser = argparse.ArgumentParser(
        description='Build PoC dataset from Synthea output'
    )
    parser.add_argument(
        '--synthea-dir',
        type=str,
        default=None,
        help='Path to Synthea CSV output directory'
    )
    parser.add_argument(
        '--output-dir',
        type=str,
        default=None,
        help='Output directory for processed data'
    )
    parser.add_argument(
        '--num-participants',
        type=int,
        default=1000,
        help='Number of participants to generate if using synthetic fallback'
    )
    
    args = parser.parse_args()
    
    project_root = get_project_root()
    
    # Determine Synthea directory
    if args.synthea_dir:
        synthea_dir = Path(args.synthea_dir)
    else:
        synthea_dir = project_root / 'data' / 'raw' / 'synthea' / 'csv'
    
    # Determine output directory
    if args.output_dir:
        output_dir = Path(args.output_dir)
    else:
        output_dir = project_root / 'data' / 'processed'
    
    print("=" * 60)
    print("  CITE Drop-Off PoC - Dataset Builder")
    print("=" * 60)
    print(f"  Synthea dir: {synthea_dir}")
    print(f"  Output dir:  {output_dir}")
    print(f"  Random seed: {RANDOM_SEED}")
    print("=" * 60)
    print()
    
    # Check if Synthea data exists
    if synthea_dir.exists() and (synthea_dir / 'patients.csv').exists():
        # Load Synthea data
        data = load_synthea_data(synthea_dir)
        
        # Create sites
        sites = create_sites(num_sites=5)
        
        # Create participants
        participants = create_participants(data['patients'], sites)
        
        # Create visits
        visits, missed_lookup = create_visits(data['encounters'], participants)
        
        # Create contacts
        contacts = create_contact_events(missed_lookup, participants)
        
        # Create demographics
        demographics = create_demographics(participants)
        
        # Save all
        save_datasets(output_dir, sites, participants, visits, contacts, demographics)
    else:
        print(f"Synthea data not found at: {synthea_dir}")
        generate_synthetic_without_synthea(output_dir, args.num_participants)
    
    print()
    print("=" * 60)
    print("  Dataset build complete!")
    print("=" * 60)
    print(f"\nNext steps:")
    print(f"  1. Run 'make migrate' to create database tables")
    print(f"  2. Run 'make seed' to load data into PostgreSQL")
    print(f"  3. Run 'make train' to train ML models")


if __name__ == '__main__':
    main()
