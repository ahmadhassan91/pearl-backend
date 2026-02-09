"""
Labeling Logic for CITE Drop-Off Prediction
============================================

Implements the dropout label generation with explicit, reproducible rules.

Dropout Definition:
- A participant is a "dropout" if:
  1. They miss >=2 consecutive scheduled visits, OR
  2. No completed visits in last 60 days after having at least 1 completed visit

- dropout_date = date of second consecutive missed visit OR 
  last scheduled visit date + 60d (whichever rule triggered)

- dropout_within_30d_flag = 1 if dropout_date within next 30 days from prediction time slice
"""

from datetime import datetime, timedelta
from typing import Optional, List, Tuple
import pandas as pd
import numpy as np


class DropoutLabeler:
    """
    Generates dropout labels from visit and contact data.
    
    Labels are generated as "time slices" - weekly snapshots that can be used
    for training time-series aware models.
    """
    
    def __init__(
        self,
        consecutive_missed_threshold: int = 2,
        inactive_days_threshold: int = 60,
        prediction_horizon_days: int = 30
    ):
        """
        Initialize labeler with configurable thresholds.
        
        Args:
            consecutive_missed_threshold: Number of consecutive missed visits for dropout
            inactive_days_threshold: Days of inactivity after completed visit for dropout
            prediction_horizon_days: Days ahead for "within X days" flag
        """
        self.consecutive_missed_threshold = consecutive_missed_threshold
        self.inactive_days_threshold = inactive_days_threshold
        self.prediction_horizon_days = prediction_horizon_days
    
    def detect_consecutive_misses(
        self,
        visits: pd.DataFrame,
        participant_id: str
    ) -> Optional[datetime]:
        """
        Detect if participant has consecutive missed visits.
        
        Args:
            visits: DataFrame with participant's visits
            participant_id: Participant ID
            
        Returns:
            Date of dropout (second missed visit) or None if no dropout detected
        """
        # Filter to participant's visits, sorted by date
        pv = visits[visits['participant_id'] == participant_id].copy()
        pv = pv.sort_values('scheduled_date')
        
        if len(pv) < self.consecutive_missed_threshold:
            return None
        
        # Track consecutive misses
        consecutive_misses = 0
        dropout_date = None
        
        for _, visit in pv.iterrows():
            if not visit['completed']:
                consecutive_misses += 1
                if consecutive_misses >= self.consecutive_missed_threshold:
                    dropout_date = visit['scheduled_date']
                    break
            else:
                consecutive_misses = 0
        
        return dropout_date
    
    def detect_inactivity(
        self,
        visits: pd.DataFrame,
        participant_id: str,
        as_of_date: datetime
    ) -> Optional[datetime]:
        """
        Detect if participant has been inactive (no completed visits in X days).
        
        Args:
            visits: DataFrame with participant's visits
            participant_id: Participant ID
            as_of_date: Date to evaluate from
            
        Returns:
            Dropout date or None if not inactive
        """
        pv = visits[visits['participant_id'] == participant_id].copy()
        completed = pv[pv['completed'] == True]
        
        if len(completed) == 0:
            return None  # Never had a completed visit
        
        # Get last completed visit
        last_completed = pd.to_datetime(completed['completed_date']).max()
        
        # Check if inactive
        days_since = (as_of_date - last_completed).days
        if days_since >= self.inactive_days_threshold:
            # Dropout date is last scheduled + threshold
            last_scheduled = pd.to_datetime(pv['scheduled_date']).max()
            return last_scheduled + timedelta(days=self.inactive_days_threshold)
        
        return None
    
    def generate_participant_label(
        self,
        visits: pd.DataFrame,
        participant_id: str,
        time_slice_date: datetime
    ) -> dict:
        """
        Generate label for a single participant at a time slice.
        
        Args:
            visits: DataFrame with all visits
            participant_id: Participant ID
            time_slice_date: Date of the time slice (prediction point)
            
        Returns:
            Label dictionary
        """
        # Filter visits up to time slice
        pv = visits[visits['participant_id'] == participant_id].copy()
        pv['scheduled_date'] = pd.to_datetime(pv['scheduled_date'])
        pv_historical = pv[pv['scheduled_date'] <= time_slice_date]
        
        # Get future visits for target
        pv_future = pv[pv['scheduled_date'] > time_slice_date]
        
        # Check for dropout
        dropout_date = None
        
        # Rule 1: Consecutive misses in historical data
        consecutive_dropout = self.detect_consecutive_misses(pv_historical, participant_id)
        if consecutive_dropout:
            dropout_date = consecutive_dropout
        
        # Rule 2: Inactivity
        if not dropout_date:
            inactivity_dropout = self.detect_inactivity(
                pv_historical, participant_id, time_slice_date
            )
            if inactivity_dropout:
                dropout_date = inactivity_dropout
        
        # Check if dropout is within prediction horizon
        dropout_within_horizon = False
        if dropout_date:
            days_to_dropout = (dropout_date - time_slice_date).days
            if 0 <= days_to_dropout <= self.prediction_horizon_days:
                dropout_within_horizon = True
        
        # Also check future visits for prospective labeling
        if not dropout_date and len(pv_future) > 0:
            # Look ahead at actual outcomes
            future_consecutive = self.detect_consecutive_misses(pv, participant_id)
            if future_consecutive and future_consecutive > time_slice_date:
                days_ahead = (future_consecutive - time_slice_date).days
                if days_ahead <= self.prediction_horizon_days:
                    dropout_within_horizon = True
                    dropout_date = future_consecutive
        
        return {
            'participant_id': participant_id,
            'time_slice_date': time_slice_date,
            'dropout_flag': dropout_date is not None,
            'dropout_date': dropout_date,
            'dropout_within_30d_flag': dropout_within_horizon,
            'label_generated_at': datetime.now()
        }
    
    def generate_all_labels(
        self,
        participants: pd.DataFrame,
        visits: pd.DataFrame,
        time_slices: List[datetime] = None,
        weekly_slices: bool = True
    ) -> pd.DataFrame:
        """
        Generate labels for all participants across time slices.
        
        Args:
            participants: DataFrame of participants
            visits: DataFrame of visits
            time_slices: Specific dates to generate labels for
            weekly_slices: If True and no time_slices, generate weekly
            
        Returns:
            DataFrame of labels
        """
        if time_slices is None and weekly_slices:
            # Generate weekly time slices from data range
            visits_df = visits.copy()
            visits_df['scheduled_date'] = pd.to_datetime(visits_df['scheduled_date'])
            
            min_date = visits_df['scheduled_date'].min()
            max_date = visits_df['scheduled_date'].max()
            
            # Generate weekly slices
            time_slices = pd.date_range(
                start=min_date + timedelta(days=30),  # Need some history
                end=max_date - timedelta(days=30),    # Need some future
                freq='W'
            ).tolist()
        
        labels = []
        
        for participant_id in participants['id'].unique():
            for ts in time_slices:
                label = self.generate_participant_label(visits, participant_id, ts)
                labels.append(label)
        
        return pd.DataFrame(labels)


def generate_labels(
    participants_csv: str,
    visits_csv: str,
    output_csv: str,
    consecutive_threshold: int = 2,
    inactive_threshold: int = 60,
    horizon_days: int = 30
) -> pd.DataFrame:
    """
    Convenience function to generate labels from CSV files.
    
    Args:
        participants_csv: Path to participants CSV
        visits_csv: Path to visits CSV
        output_csv: Path to save labels CSV
        consecutive_threshold: Consecutive missed visits for dropout
        inactive_threshold: Days of inactivity for dropout
        horizon_days: Prediction horizon in days
        
    Returns:
        Labels DataFrame
    """
    participants = pd.read_csv(participants_csv)
    visits = pd.read_csv(visits_csv)
    
    labeler = DropoutLabeler(
        consecutive_missed_threshold=consecutive_threshold,
        inactive_days_threshold=inactive_threshold,
        prediction_horizon_days=horizon_days
    )
    
    labels = labeler.generate_all_labels(participants, visits)
    labels.to_csv(output_csv, index=False)
    
    print(f"Generated {len(labels)} labels")
    print(f"Dropout rate: {labels['dropout_flag'].mean():.1%}")
    print(f"30-day dropout rate: {labels['dropout_within_30d_flag'].mean():.1%}")
    
    return labels


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate dropout labels")
    parser.add_argument("--participants", required=True, help="Participants CSV")
    parser.add_argument("--visits", required=True, help="Visits CSV")
    parser.add_argument("--output", required=True, help="Output labels CSV")
    
    args = parser.parse_args()
    
    generate_labels(args.participants, args.visits, args.output)
