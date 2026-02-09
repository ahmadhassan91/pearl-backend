"""Tests for feature engineering."""

import pytest
import pandas as pd
from datetime import datetime, timedelta

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from packages.ml.features import FeatureEngineer, FEATURE_DEFINITIONS


@pytest.fixture
def sample_participant():
    return pd.Series({
        'id': 'P001',
        'site_id': 'SITE-001',
        'age_band': '30-44',
        'sex': 'M',
        'language': 'en',
        'distance_km': 15.5
    })


@pytest.fixture
def sample_visits():
    base_date = datetime(2023, 3, 1)
    return pd.DataFrame({
        'id': ['V001', 'V002', 'V003'],
        'participant_id': ['P001', 'P001', 'P001'],
        'scheduled_date': [
            base_date - timedelta(days=20),
            base_date - timedelta(days=10),
            base_date - timedelta(days=3),
        ],
        'completed': [True, True, False],
        'completed_date': [
            base_date - timedelta(days=20),
            base_date - timedelta(days=10),
            None,
        ]
    })


@pytest.fixture
def sample_contacts():
    base_date = datetime(2023, 3, 1)
    return pd.DataFrame({
        'id': ['C001', 'C002'],
        'participant_id': ['P001', 'P001'],
        'timestamp': [
            base_date - timedelta(days=5),
            base_date - timedelta(days=2),
        ],
        'outcome': ['no_answer', 'answered'],
        'duration_seconds': [30, 180]
    })


@pytest.fixture
def sample_sites():
    return pd.DataFrame({
        'site_id': ['SITE-001'],
        'baseline_dropout_rate': [0.15]
    })


class TestFeatureEngineer:
    
    def test_init(self):
        engineer = FeatureEngineer()
        assert len(engineer.feature_definitions) > 0
    
    def test_compute_visit_features(self, sample_visits):
        engineer = FeatureEngineer()
        as_of_date = datetime(2023, 3, 1)
        
        features = engineer.compute_visit_features(sample_visits, 'P001', as_of_date)
        
        assert 'missed_visits_7d' in features
        assert 'missed_visits_30d' in features
        assert 'adherence_ratio_30d' in features
        assert 'days_since_last_completed_visit' in features
    
    def test_compute_engagement_features(self, sample_contacts):
        engineer = FeatureEngineer()
        as_of_date = datetime(2023, 3, 1)
        
        features = engineer.compute_engagement_features(sample_contacts, 'P001', as_of_date)
        
        assert 'calls_7d' in features
        assert 'calls_30d' in features
        assert 'answered_ratio_30d' in features
        assert 'days_since_last_contact' in features
    
    def test_compute_structural_features(self, sample_participant, sample_sites):
        engineer = FeatureEngineer()
        
        features = engineer.compute_structural_features(sample_participant, sample_sites)
        
        assert 'distance_km' in features
        assert 'site_baseline_dropout_rate' in features
        assert 'age_band_30-44' in features
        assert features['age_band_30-44'] == 1
        assert 'sex_M' in features
        assert features['sex_M'] == 1
    
    def test_compute_participant_features(
        self, sample_participant, sample_visits, sample_contacts, sample_sites
    ):
        engineer = FeatureEngineer()
        as_of_date = datetime(2023, 3, 1)
        
        features = engineer.compute_participant_features(
            sample_participant,
            sample_visits,
            sample_contacts,
            sample_sites,
            as_of_date
        )
        
        assert 'participant_id' in features
        assert features['participant_id'] == 'P001'
        # Should have all feature types
        assert 'missed_visits_30d' in features
        assert 'calls_30d' in features
        assert 'distance_km' in features


class TestFeatureDefinitions:
    
    def test_all_features_have_required_fields(self):
        required_fields = ['name', 'description', 'type', 'missingness_rule']
        
        for feat in FEATURE_DEFINITIONS:
            for field in required_fields:
                assert field in feat, f"Feature {feat.get('name', 'unknown')} missing {field}"
    
    def test_generate_feature_docs(self):
        engineer = FeatureEngineer()
        docs = engineer.generate_feature_docs()
        
        assert '# Feature Definitions' in docs
        assert 'missed_visits_7d' in docs
        assert 'Missingness Handling' in docs
