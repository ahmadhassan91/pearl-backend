"""Tests for labeling logic."""

import pytest
import pandas as pd
from datetime import datetime, timedelta

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from packages.ml.labeling import DropoutLabeler


@pytest.fixture
def sample_participants():
    return pd.DataFrame({
        'id': ['P001', 'P002', 'P003'],
        'site_id': ['SITE-001', 'SITE-001', 'SITE-001'],
        'enrollment_date': ['2023-01-01', '2023-01-15', '2023-02-01']
    })


@pytest.fixture
def sample_visits():
    base_date = datetime(2023, 3, 1)
    return pd.DataFrame({
        'id': ['V001', 'V002', 'V003', 'V004', 'V005', 'V006'],
        'participant_id': ['P001', 'P001', 'P001', 'P002', 'P002', 'P003'],
        'scheduled_date': [
            base_date,
            base_date + timedelta(days=14),
            base_date + timedelta(days=28),
            base_date,
            base_date + timedelta(days=14),
            base_date,
        ],
        'completed': [True, False, False, True, True, True],
        'completed_date': [
            base_date,
            None,
            None,
            base_date,
            base_date + timedelta(days=14),
            base_date,
        ]
    })


class TestDropoutLabeler:
    
    def test_init_defaults(self):
        labeler = DropoutLabeler()
        assert labeler.consecutive_missed_threshold == 2
        assert labeler.inactive_days_threshold == 60
        assert labeler.prediction_horizon_days == 30
    
    def test_consecutive_misses_detected(self, sample_visits):
        labeler = DropoutLabeler(consecutive_missed_threshold=2)
        dropout_date = labeler.detect_consecutive_misses(sample_visits, 'P001')
        # P001 has 2 consecutive missed visits
        assert dropout_date is not None
    
    def test_no_consecutive_misses(self, sample_visits):
        labeler = DropoutLabeler(consecutive_missed_threshold=2)
        dropout_date = labeler.detect_consecutive_misses(sample_visits, 'P002')
        # P002 has all completed visits
        assert dropout_date is None
    
    def test_generate_participant_label(self, sample_visits):
        labeler = DropoutLabeler()
        time_slice = datetime(2023, 4, 1)
        
        label = labeler.generate_participant_label(sample_visits, 'P001', time_slice)
        
        assert 'participant_id' in label
        assert 'dropout_flag' in label
        assert 'dropout_within_30d_flag' in label
        assert label['participant_id'] == 'P001'


class TestLabelingIntegration:
    
    def test_full_labeling_pipeline(self, sample_participants, sample_visits):
        labeler = DropoutLabeler()
        time_slices = [datetime(2023, 3, 15), datetime(2023, 4, 1)]
        
        labels = labeler.generate_all_labels(
            sample_participants,
            sample_visits,
            time_slices=time_slices
        )
        
        assert len(labels) == len(sample_participants) * len(time_slices)
        assert 'participant_id' in labels.columns
        assert 'dropout_flag' in labels.columns
        assert 'time_slice_date' in labels.columns
