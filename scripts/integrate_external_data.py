#!/usr/bin/env python3
"""
Integrate External Datasets into CITE PoC
==========================================

This script integrates data from:
1. Kaggle Medical No-Show dataset - for training features
2. ClinicalTrials.gov - for trial metadata enrichment

The no-show dataset provides real-world patterns of appointment adherence
that can supplement our synthetic Synthea data.
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import numpy as np

# Paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"


def load_kaggle_noshow():
    """Load and preprocess Kaggle no-show dataset."""
    noshow_path = RAW_DIR / "noshow" / "KaggleV2-May-2016.csv"
    
    if not noshow_path.exists():
        print(f"⚠️  Kaggle dataset not found at {noshow_path}")
        print("   Run: make fetch-noshow to download")
        return None
    
    print(f"Loading Kaggle no-show data from {noshow_path}...")
    df = pd.read_csv(noshow_path)
    
    print(f"  Total records: {len(df):,}")
    print(f"  No-show rate: {(df['No-show'] == 'Yes').mean():.1%}")
    
    # Preprocess
    df['no_show_flag'] = (df['No-show'] == 'Yes').astype(int)
    df['scheduled_date'] = pd.to_datetime(df['ScheduledDay'])
    df['appointment_date'] = pd.to_datetime(df['AppointmentDay'])
    df['lead_time_days'] = (df['appointment_date'] - df['scheduled_date']).dt.days
    
    # Map to our age bands
    def age_to_band(age):
        if age < 18: return '0-17'
        elif age < 30: return '18-29'
        elif age < 45: return '30-44'
        elif age < 60: return '45-59'
        elif age < 75: return '60-74'
        else: return '75+'
    
    df['age_band'] = df['Age'].apply(age_to_band)
    df['sex'] = df['Gender']
    
    return df


def extract_noshow_features():
    """Extract useful features from Kaggle data for model training."""
    df = load_kaggle_noshow()
    if df is None:
        return None
    
    print("\nExtracting features from Kaggle data...")
    
    # Calculate aggregate statistics by demographic group
    demographics = df.groupby(['age_band', 'sex']).agg({
        'no_show_flag': ['mean', 'count'],
        'lead_time_days': 'mean',
        'SMS_received': 'mean',
    }).reset_index()
    
    demographics.columns = ['age_band', 'sex', 'noshow_rate', 'sample_count', 
                           'avg_lead_time', 'sms_rate']
    
    # Save demographic patterns
    output_path = PROCESSED_DIR / "kaggle_demographic_patterns.csv"
    demographics.to_csv(output_path, index=False)
    print(f"Saved demographic patterns to {output_path}")
    
    # Calculate neighborhood patterns
    neighborhood = df.groupby('Neighbourhood').agg({
        'no_show_flag': ['mean', 'count']
    }).reset_index()
    neighborhood.columns = ['neighborhood', 'noshow_rate', 'count']
    neighborhood = neighborhood[neighborhood['count'] >= 50]  # Filter low counts
    
    output_path = PROCESSED_DIR / "kaggle_neighborhood_patterns.csv"
    neighborhood.to_csv(output_path, index=False)
    print(f"Saved neighborhood patterns to {output_path}")
    
    # Feature importance analysis: which factors predict no-show?
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import LabelEncoder
    
    # Prepare features
    feature_df = df[['Age', 'Gender', 'lead_time_days', 'Scholarship', 
                     'Hipertension', 'Diabetes', 'Alcoholism', 
                     'SMS_received', 'no_show_flag']].dropna()
    
    le = LabelEncoder()
    feature_df['Gender_enc'] = le.fit_transform(feature_df['Gender'])
    
    X = feature_df[['Age', 'Gender_enc', 'lead_time_days', 'Scholarship', 
                    'Hipertension', 'Diabetes', 'Alcoholism', 'SMS_received']]
    y = feature_df['no_show_flag']
    
    # Train simple RF to get feature importance
    rf = RandomForestClassifier(n_estimators=50, max_depth=5, random_state=42)
    rf.fit(X, y)
    
    importance = pd.DataFrame({
        'feature': X.columns,
        'importance': rf.feature_importances_
    }).sort_values('importance', ascending=False)
    
    output_path = PROCESSED_DIR / "kaggle_feature_importance.csv"
    importance.to_csv(output_path, index=False)
    print(f"Saved feature importance to {output_path}")
    
    print("\nTop predictors of no-show from Kaggle data:")
    for _, row in importance.head(5).iterrows():
        print(f"  {row['feature']}: {row['importance']:.3f}")
    
    return demographics


def load_clinicaltrials():
    """Load ClinicalTrials.gov data."""
    ctg_path = PROCESSED_DIR / "ctg_trials.csv"
    
    if not ctg_path.exists():
        print(f"⚠️  ClinicalTrials.gov data not found at {ctg_path}")
        print("   Run: make fetch-ctg to download")
        return None
    
    print(f"\nLoading ClinicalTrials.gov data from {ctg_path}...")
    df = pd.read_csv(ctg_path)
    
    print(f"  Total trials: {len(df)}")
    print(f"  Study types: {df['study_type'].value_counts().to_dict()}")
    
    return df


def enrich_site_data():
    """Use CTG data to enrich site metadata with trial characteristics."""
    ctg = load_clinicaltrials()
    if ctg is None:
        return None
    
    print("\nExtracting trial characteristics from CTG data...")
    
    # Aggregate by location country
    by_country = ctg.groupby('location_countries').agg({
        'nct_id': 'count',
        'enrollment_count': ['mean', 'median'],
    }).reset_index()
    by_country.columns = ['country', 'trial_count', 'avg_enrollment', 'median_enrollment']
    
    output_path = PROCESSED_DIR / "ctg_country_stats.csv"
    by_country.to_csv(output_path, index=False)
    print(f"Saved country statistics to {output_path}")
    
    # Study type distribution
    study_types = ctg['study_type'].value_counts().reset_index()
    study_types.columns = ['study_type', 'count']
    
    output_path = PROCESSED_DIR / "ctg_study_types.csv"
    study_types.to_csv(output_path, index=False)
    print(f"Saved study type distribution to {output_path}")
    
    return by_country


def create_combined_training_data():
    """
    Create enhanced training dataset combining:
    - Synthea-based participant data
    - Kaggle no-show patterns
    - CTG trial metadata
    """
    print("\n" + "="*60)
    print("Creating Combined Training Dataset")
    print("="*60)
    
    # Load base participants
    participants_path = PROCESSED_DIR / "participants.csv"
    if not participants_path.exists():
        print("⚠️  No participants.csv found. Run: make gen-data first")
        return None
    
    participants = pd.read_csv(participants_path)
    print(f"Loaded {len(participants)} participants")
    
    # Load Kaggle demographic patterns
    kaggle_patterns_path = PROCESSED_DIR / "kaggle_demographic_patterns.csv"
    if kaggle_patterns_path.exists():
        kaggle_patterns = pd.read_csv(kaggle_patterns_path)
        
        # Merge Kaggle patterns into participants
        participants = participants.merge(
            kaggle_patterns[['age_band', 'sex', 'noshow_rate', 'avg_lead_time']],
            on=['age_band', 'sex'],
            how='left'
        )
        participants['external_noshow_rate'] = participants['noshow_rate'].fillna(0.2)
        participants['external_lead_time'] = participants['avg_lead_time'].fillna(7)
        participants = participants.drop(columns=['noshow_rate', 'avg_lead_time'], errors='ignore')
        
        print("  ✓ Merged Kaggle demographic patterns")
    
    # Save enhanced participants
    output_path = PROCESSED_DIR / "participants_enhanced.csv"
    participants.to_csv(output_path, index=False)
    print(f"\nSaved enhanced participants to {output_path}")
    
    return participants


def main():
    print("="*60)
    print("  CITE Drop-Off - External Data Integration")
    print("="*60)
    
    # Create processed directory if needed
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    
    # Step 1: Extract Kaggle features
    print("\n[1/3] Processing Kaggle No-Show Dataset")
    print("-" * 40)
    extract_noshow_features()
    
    # Step 2: Process CTG data
    print("\n[2/3] Processing ClinicalTrials.gov Data")
    print("-" * 40)
    enrich_site_data()
    
    # Step 3: Create combined training data
    print("\n[3/3] Creating Combined Training Dataset")
    print("-" * 40)
    result = create_combined_training_data()
    
    print("\n" + "="*60)
    print("  Integration Complete!")
    print("="*60)
    
    if result is not None:
        print(f"\nGenerated files in {PROCESSED_DIR}:")
        for f in PROCESSED_DIR.glob("*.csv"):
            size_kb = f.stat().st_size / 1024
            print(f"  - {f.name} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
