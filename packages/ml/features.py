"""
Feature Engineering for CITE Drop-Off Prediction
=================================================

Implements the required feature set with proper documentation and missingness handling.

Feature Categories:
1. Visit adherence: missed_visits_Xd, adherence_ratio_30d, days_since_last_completed_visit
2. Engagement: calls_Xd, answered_ratio_30d, days_since_last_contact
3. Structural: distance_km, language (one-hot), site_baseline_dropout_rate
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import pandas as pd
import numpy as np


# Feature definitions with metadata
FEATURE_DEFINITIONS = [
    # Visit adherence features
    {
        "name": "missed_visits_7d",
        "description": "Number of missed visits in the last 7 days",
        "type": "int",
        "missingness_rule": "Fill with 0 (no visits = no misses)"
    },
    {
        "name": "missed_visits_14d",
        "description": "Number of missed visits in the last 14 days",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "missed_visits_30d",
        "description": "Number of missed visits in the last 30 days",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "adherence_ratio_30d",
        "description": "Ratio of completed to scheduled visits in last 30 days",
        "type": "float",
        "missingness_rule": "Fill with 1.0 (if no scheduled visits, assume adherent)"
    },
    {
        "name": "days_since_last_completed_visit",
        "description": "Days since participant's last completed visit",
        "type": "int",
        "missingness_rule": "Fill with 999 (never completed = very high)"
    },
    # Engagement features
    {
        "name": "calls_7d",
        "description": "Number of contact attempts in last 7 days",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "calls_14d",
        "description": "Number of contact attempts in last 14 days",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "calls_30d",
        "description": "Number of contact attempts in last 30 days",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "answered_ratio_30d",
        "description": "Ratio of answered calls to total calls in last 30 days",
        "type": "float",
        "missingness_rule": "Fill with 0.5 (neutral assumption if no calls)"
    },
    {
        "name": "days_since_last_contact",
        "description": "Days since last contact attempt",
        "type": "int",
        "missingness_rule": "Fill with 999 (no contacts = very high)"
    },
    # Structural features
    {
        "name": "distance_km",
        "description": "Distance from participant to site in kilometers",
        "type": "float",
        "missingness_rule": "Fill with median distance"
    },
    {
        "name": "site_baseline_dropout_rate",
        "description": "Historical dropout rate at the participant's site",
        "type": "float",
        "missingness_rule": "Fill with global mean dropout rate"
    },
    {
        "name": "age_band_18-29",
        "description": "One-hot: Age band 18-29",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "age_band_30-44",
        "description": "One-hot: Age band 30-44",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "age_band_45-59",
        "description": "One-hot: Age band 45-59",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "age_band_60-74",
        "description": "One-hot: Age band 60-74",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "age_band_75+",
        "description": "One-hot: Age band 75+",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "sex_M",
        "description": "One-hot: Sex male",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "sex_F",
        "description": "One-hot: Sex female",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "language_en",
        "description": "One-hot: Language English",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "language_es",
        "description": "One-hot: Language Spanish",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "language_zh",
        "description": "One-hot: Language Chinese",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "language_pt",
        "description": "One-hot: Language Portuguese",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
    {
        "name": "language_vi",
        "description": "One-hot: Language Vietnamese",
        "type": "int",
        "missingness_rule": "Fill with 0"
    },
]


class FeatureEngineer:
    """
    Computes features for dropout prediction model.
    
    All features are computed as of a specific time slice date to ensure
    no data leakage.
    """
    
    def __init__(self, feature_definitions: List[Dict] = None):
        """Initialize with feature definitions."""
        self.feature_definitions = feature_definitions or FEATURE_DEFINITIONS
    
    def compute_visit_features(
        self,
        visits: pd.DataFrame,
        participant_id: str,
        as_of_date: datetime
    ) -> Dict[str, Any]:
        """Compute visit-related features."""
        pv = visits[visits['participant_id'] == participant_id].copy()
        pv['scheduled_date'] = pd.to_datetime(pv['scheduled_date'])
        pv['completed_date'] = pd.to_datetime(pv['completed_date'])
        
        # Filter to visits before as_of_date
        pv = pv[pv['scheduled_date'] <= as_of_date]
        
        features = {}
        
        # Missed visits by time window
        for days in [7, 14, 30]:
            cutoff = as_of_date - timedelta(days=days)
            window = pv[pv['scheduled_date'] >= cutoff]
            missed = len(window[window['completed'] == False])
            features[f'missed_visits_{days}d'] = missed
        
        # Adherence ratio (30d)
        cutoff_30d = as_of_date - timedelta(days=30)
        window_30d = pv[pv['scheduled_date'] >= cutoff_30d]
        if len(window_30d) > 0:
            completed_count = len(window_30d[window_30d['completed'] == True])
            features['adherence_ratio_30d'] = completed_count / len(window_30d)
        else:
            features['adherence_ratio_30d'] = 1.0  # No scheduled = adherent
        
        # Days since last completed visit
        completed = pv[pv['completed'] == True]
        if len(completed) > 0:
            last_completed = completed['completed_date'].max()
            features['days_since_last_completed_visit'] = (as_of_date - last_completed).days
        else:
            features['days_since_last_completed_visit'] = 999
        
        return features
    
    def compute_engagement_features(
        self,
        contacts: pd.DataFrame,
        participant_id: str,
        as_of_date: datetime
    ) -> Dict[str, Any]:
        """Compute engagement/contact features."""
        pc = contacts[contacts['participant_id'] == participant_id].copy()
        pc['timestamp'] = pd.to_datetime(pc['timestamp'])
        
        # Filter to contacts before as_of_date
        pc = pc[pc['timestamp'] <= as_of_date]
        
        features = {}
        
        # Calls by time window
        for days in [7, 14, 30]:
            cutoff = as_of_date - timedelta(days=days)
            window = pc[pc['timestamp'] >= cutoff]
            features[f'calls_{days}d'] = len(window)
        
        # Answered ratio (30d)
        cutoff_30d = as_of_date - timedelta(days=30)
        window_30d = pc[pc['timestamp'] >= cutoff_30d]
        if len(window_30d) > 0:
            answered = len(window_30d[window_30d['outcome'] == 'answered'])
            features['answered_ratio_30d'] = answered / len(window_30d)
        else:
            features['answered_ratio_30d'] = 0.5  # Neutral assumption
        
        # Days since last contact
        if len(pc) > 0:
            last_contact = pc['timestamp'].max()
            features['days_since_last_contact'] = (as_of_date - last_contact).days
        else:
            features['days_since_last_contact'] = 999
        
        return features
    
    def compute_structural_features(
        self,
        participant: pd.Series,
        sites: pd.DataFrame
    ) -> Dict[str, Any]:
        """Compute structural/demographic features."""
        features = {}
        
        # Distance
        features['distance_km'] = participant.get('distance_km', 10.0)
        
        # Site dropout rate
        site_id = participant.get('site_id')
        if sites is not None and site_id:
            site = sites[sites['site_id'] == site_id]
            if len(site) > 0:
                features['site_baseline_dropout_rate'] = site.iloc[0].get(
                    'baseline_dropout_rate', 0.15
                )
            else:
                features['site_baseline_dropout_rate'] = 0.15
        else:
            features['site_baseline_dropout_rate'] = 0.15
        
        # One-hot encode age_band
        age_bands = ['18-29', '30-44', '45-59', '60-74', '75+']
        for ab in age_bands:
            features[f'age_band_{ab}'] = 1 if participant.get('age_band') == ab else 0
        
        # One-hot encode sex
        features['sex_M'] = 1 if participant.get('sex') == 'M' else 0
        features['sex_F'] = 1 if participant.get('sex') == 'F' else 0
        
        # One-hot encode language
        languages = ['en', 'es', 'zh', 'pt', 'vi']
        for lang in languages:
            features[f'language_{lang}'] = 1 if participant.get('language') == lang else 0
        
        return features
    
    def compute_participant_features(
        self,
        participant: pd.Series,
        visits: pd.DataFrame,
        contacts: pd.DataFrame,
        sites: pd.DataFrame,
        as_of_date: datetime
    ) -> Dict[str, Any]:
        """Compute all features for a single participant."""
        participant_id = participant['id']
        
        features = {'participant_id': participant_id, 'time_slice_date': as_of_date}
        
        # Visit features
        features.update(self.compute_visit_features(visits, participant_id, as_of_date))
        
        # Engagement features
        features.update(self.compute_engagement_features(contacts, participant_id, as_of_date))
        
        # Structural features
        features.update(self.compute_structural_features(participant, sites))
        
        return features
    
    def compute_all_features(
        self,
        participants: pd.DataFrame,
        visits: pd.DataFrame,
        contacts: pd.DataFrame,
        sites: pd.DataFrame,
        time_slices: List[datetime]
    ) -> pd.DataFrame:
        """
        Compute features for all participants across time slices.
        
        Args:
            participants: DataFrame of participants
            visits: DataFrame of visits
            contacts: DataFrame of contact events
            sites: DataFrame of sites
            time_slices: List of datetime objects for time slices
            
        Returns:
            DataFrame with features for each participant-time_slice pair
        """
        all_features = []
        
        total = len(participants) * len(time_slices)
        processed = 0
        
        for _, participant in participants.iterrows():
            for ts in time_slices:
                features = self.compute_participant_features(
                    participant, visits, contacts, sites, ts
                )
                all_features.append(features)
                processed += 1
                
                if processed % 1000 == 0:
                    print(f"  Processed {processed}/{total} feature rows...")
        
        return pd.DataFrame(all_features)
    
    def get_feature_columns(self) -> List[str]:
        """Get list of feature column names (excluding IDs and dates)."""
        return [f['name'] for f in self.feature_definitions]
    
    def generate_feature_docs(self) -> str:
        """Generate markdown documentation for features."""
        lines = ["# Feature Definitions\n"]
        lines.append("| Feature | Description | Type | Missingness Handling |")
        lines.append("|---------|-------------|------|----------------------|")
        
        for feat in self.feature_definitions:
            lines.append(
                f"| `{feat['name']}` | {feat['description']} | "
                f"{feat['type']} | {feat['missingness_rule']} |"
            )
        
        return "\n".join(lines)


def compute_features(
    participants_csv: str,
    visits_csv: str,
    contacts_csv: str,
    sites_csv: str,
    labels_csv: str,
    output_csv: str
) -> pd.DataFrame:
    """
    Convenience function to compute features from CSV files.
    
    Joins features with labels for training dataset.
    """
    participants = pd.read_csv(participants_csv)
    visits = pd.read_csv(visits_csv)
    contacts = pd.read_csv(contacts_csv)
    sites = pd.read_csv(sites_csv)
    labels = pd.read_csv(labels_csv)
    
    # Get unique time slices from labels
    labels['time_slice_date'] = pd.to_datetime(labels['time_slice_date'])
    time_slices = labels['time_slice_date'].unique().tolist()
    
    print(f"Computing features for {len(participants)} participants across {len(time_slices)} time slices...")
    
    engineer = FeatureEngineer()
    features = engineer.compute_all_features(
        participants, visits, contacts, sites, time_slices
    )
    
    # Merge with labels
    features['time_slice_date'] = pd.to_datetime(features['time_slice_date'])
    merged = features.merge(
        labels[['participant_id', 'time_slice_date', 'dropout_within_30d_flag', 'dropout_flag']],
        on=['participant_id', 'time_slice_date'],
        how='left'
    )
    
    merged.to_csv(output_csv, index=False)
    print(f"Saved {len(merged)} feature rows to {output_csv}")
    
    return merged


if __name__ == "__main__":
    # Generate feature documentation
    engineer = FeatureEngineer()
    docs = engineer.generate_feature_docs()
    print(docs)
